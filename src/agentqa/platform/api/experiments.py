from __future__ import annotations

from pathlib import Path
from typing import Any
from uuid import UUID

import yaml
from fastapi import APIRouter, Request

from agentqa.contracts.errors import ErrorCode, FieldError
from agentqa.contracts.values import StrictModel
from agentqa.platform.api.deps import authenticate, enforce_browser_guard, get_runtime, to_api_error
from agentqa.platform.api.error_models import ApiError, FieldErrorModel
from agentqa.platform.experiments.manifests import ExperimentManifest, validate_manifest
from agentqa.platform.experiments.runner import ExperimentService, ExperimentValidationError
from agentqa.platform.identity.models import IdentityError, Permission
from agentqa.platform.storage.roles import ROLE_API

router = APIRouter(prefix="/api/v1", tags=["experiments"])

REPO_ROOT = Path(__file__).resolve().parents[4]
EXPERIMENTS_DIR = REPO_ROOT / "benchmarks" / "experiments"


class RevisionCreateRequest(StrictModel):
    logical_key: str
    content: dict[str, Any]


class PresetImportRequest(StrictModel):
    preset_id: str


class PresetInfo(StrictModel):
    preset_id: str
    filename: str
    experiment_id: str
    version: str
    research_question: str
    arms: int
    cases: int


class PresetListResponse(StrictModel):
    items: list[PresetInfo]


class RevisionResponse(StrictModel):
    revision_id: UUID
    experiment_id: UUID
    logical_key: str
    revision_no: int
    content_digest: str


class RevisionListResponse(StrictModel):
    items: list[RevisionResponse]


class ExecuteResponse(StrictModel):
    revision_id: UUID
    attempt_no: int
    slots: int
    completed: int
    blocked: int
    errors: int


async def _require(
    request: Request,
    workspace_id: UUID,
    *,
    permission: Permission = Permission.WORKSPACE_READ,
    mutate: bool = False,
):
    principal = await authenticate(request)
    if mutate:
        enforce_browser_guard(request, principal)
    runtime = get_runtime(request)
    try:
        await runtime.authorization.require(workspace_id=workspace_id, user_id=principal.user_id, permission=permission)
    except IdentityError as error:
        raise to_api_error(error) from error
    return principal


class _WorkspaceSlotRunner:
    def __init__(self, *, runtime, workspace_id: UUID, principal_id: UUID, actor: str) -> None:
        self._runtime = runtime
        self._workspace_id = workspace_id
        self._principal_id = principal_id
        self._actor = actor

    async def run_slot(self, slot, arm_payload: dict[str, Any]) -> dict[str, Any]:
        if getattr(self._runtime, "embedded_worker", None) is None:
            return {"status": "blocked", "blocked_reason": "embedded_worker_disabled"}
        return {
            "status": "blocked",
            "blocked_reason": "live_experiment_requires_cli_harness",
            "arm_id": arm_payload.get("arm_id"),
            "case_key": slot.case_key,
        }


def _field_errors_from_validation(error: ExperimentValidationError) -> list[FieldErrorModel]:
    raw_errors = getattr(error, "errors", None) or []
    result: list[FieldErrorModel] = []
    for item in raw_errors:
        if isinstance(item, FieldError):
            result.append(FieldErrorModel.model_validate(item.model_dump(mode="json")))
        elif isinstance(item, dict):
            path = tuple(str(part) for part in (item.get("path") or ()))
            result.append(
                FieldErrorModel(
                    path=path,
                    code=ErrorCode.INPUT_INVALID,
                    message=str(item.get("message") or str(item)),
                )
            )
        else:
            result.append(FieldErrorModel(path=(), code=ErrorCode.INPUT_INVALID, message=str(item)))
    if not result:
        result.append(FieldErrorModel(path=(), code=ErrorCode.INPUT_INVALID, message=str(error)))
    return result


@router.get("/workspaces/{workspace_id}/experiments/presets", response_model=PresetListResponse)
async def list_presets(request: Request, workspace_id: UUID) -> PresetListResponse:
    await _require(request, workspace_id)
    items: list[PresetInfo] = []
    if EXPERIMENTS_DIR.is_dir():
        for path in sorted(EXPERIMENTS_DIR.glob("*.yaml")):
            try:
                doc = yaml.safe_load(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(doc, dict) or doc.get("schema_version") != "experiment-manifest/1":
                continue
            try:
                manifest = ExperimentManifest.model_validate(doc)
            except Exception:
                continue
            if any(item.blocking for item in validate_manifest(manifest)):
                continue
            corpus = doc.get("corpus") or {}
            case_count = sum(len(v) for v in corpus.values() if isinstance(v, list))
            items.append(
                PresetInfo(
                    preset_id=path.stem,
                    filename=path.name,
                    experiment_id=str(doc.get("experiment_id") or path.stem),
                    version=str(doc.get("version") or "1"),
                    research_question=str(doc.get("research_question") or "rq1"),
                    arms=len(doc.get("arms") or []),
                    cases=case_count,
                )
            )
    return PresetListResponse(items=items)


@router.post(
    "/workspaces/{workspace_id}/experiments/import-preset",
    status_code=201,
    response_model=RevisionResponse,
)
async def import_preset(request: Request, workspace_id: UUID, body: PresetImportRequest) -> RevisionResponse:
    principal = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutate=True)
    runtime = get_runtime(request)
    safe_stem = Path(body.preset_id).name
    target = EXPERIMENTS_DIR / f"{safe_stem}.yaml"
    if not target.is_file():
        raise ApiError(
            status_code=404,
            code=ErrorCode.NOT_FOUND,
            message=f"Không tìm thấy preset manifest '{body.preset_id}'",
        )
    content = yaml.safe_load(target.read_text(encoding="utf-8"))
    if not isinstance(content, dict):
        raise ApiError(status_code=422, code=ErrorCode.INPUT_INVALID, message="Preset YAML không hợp lệ")
    logical_key = f"{content.get('experiment_id', safe_stem)}-{content.get('version', '1')}"
    service = ExperimentService(runtime.engines[ROLE_API])
    try:
        view = await service.create_revision(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            logical_key=logical_key,
            content=content,
        )
    except ExperimentValidationError as error:
        raise ApiError(
            status_code=422,
            code=ErrorCode.INPUT_INVALID,
            message="Manifest không tương thích",
            field_errors=_field_errors_from_validation(error),
        ) from error
    return RevisionResponse(
        revision_id=view.revision_id,
        experiment_id=view.experiment_id,
        logical_key=view.logical_key,
        revision_no=view.revision_no,
        content_digest=view.content_digest,
    )


@router.post("/workspaces/{workspace_id}/experiments/revisions", status_code=201, response_model=RevisionResponse)
async def create_revision(request: Request, workspace_id: UUID, body: RevisionCreateRequest) -> RevisionResponse:
    principal = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutate=True)
    runtime = get_runtime(request)
    service = ExperimentService(runtime.engines[ROLE_API])
    try:
        view = await service.create_revision(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            actor=principal.username,
            logical_key=body.logical_key,
            content=body.content,
        )
    except ExperimentValidationError as error:
        raise ApiError(
            status_code=422,
            code=ErrorCode.INPUT_INVALID,
            message="Manifest không tương thích",
            field_errors=_field_errors_from_validation(error),
        ) from error
    return RevisionResponse(
        revision_id=view.revision_id,
        experiment_id=view.experiment_id,
        logical_key=view.logical_key,
        revision_no=view.revision_no,
        content_digest=view.content_digest,
    )


@router.get("/workspaces/{workspace_id}/experiments/revisions", response_model=RevisionListResponse)
async def list_revisions(request: Request, workspace_id: UUID) -> RevisionListResponse:
    principal = await _require(request, workspace_id)
    runtime = get_runtime(request)
    service = ExperimentService(runtime.engines[ROLE_API])
    views = await service.list_revisions(workspace_id=workspace_id, principal_id=principal.user_id)
    return RevisionListResponse(
        items=[
            RevisionResponse(
                revision_id=view.revision_id,
                experiment_id=view.experiment_id,
                logical_key=view.logical_key,
                revision_no=view.revision_no,
                content_digest=view.content_digest,
            )
            for view in views
        ]
    )


@router.post("/workspaces/{workspace_id}/experiments/revisions/{revision_id}/execute", response_model=ExecuteResponse)
async def execute_revision(request: Request, workspace_id: UUID, revision_id: UUID) -> ExecuteResponse:
    principal = await _require(request, workspace_id, permission=Permission.RUN_SUBMIT, mutate=True)
    runtime = get_runtime(request)
    service = ExperimentService(runtime.engines[ROLE_API])
    runner = _WorkspaceSlotRunner(
        runtime=runtime,
        workspace_id=workspace_id,
        principal_id=principal.user_id,
        actor=principal.username,
    )
    try:
        summary = await service.execute(
            workspace_id=workspace_id,
            principal_id=principal.user_id,
            revision_id=revision_id,
            slot_runner=runner,
        )
    except KeyError as error:
        raise ApiError(status_code=404, code=ErrorCode.NOT_FOUND, message=str(error)) from error
    return ExecuteResponse(
        revision_id=revision_id,
        attempt_no=summary["attempt_no"],
        slots=summary["slots"],
        completed=summary["completed"],
        blocked=summary["blocked"],
        errors=summary["errors"],
    )


@router.get("/workspaces/{workspace_id}/experiments/revisions/{revision_id}/results")
async def revision_results(request: Request, workspace_id: UUID, revision_id: UUID) -> dict[str, Any]:
    from agentqa.platform.experiments import ExperimentManifest, compute_analysis

    principal = await _require(request, workspace_id)
    runtime = get_runtime(request)
    service = ExperimentService(runtime.engines[ROLE_API])
    try:
        results = await service.results(
            workspace_id=workspace_id, principal_id=principal.user_id, revision_id=revision_id
        )
    except KeyError as error:
        raise ApiError(status_code=404, code=ErrorCode.NOT_FOUND, message=str(error)) from error
    manifest = ExperimentManifest.model_validate(results["manifest"])
    results["analysis"] = compute_analysis(manifest, results["slots"])
    return results
