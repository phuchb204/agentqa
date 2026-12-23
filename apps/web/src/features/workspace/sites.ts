import type { ApiClient } from "../../api/client";
export function siteKey(workspace: string) {
  return "agentqa.environment." + workspace;
}

export function runPolicyKey(workspace: string, scope: string) {
  return `agentqa.run-policy.${workspace}.${scope}`;
}

export function loadRunPolicy(workspace: string, scope: string, fallback = "jev_cascade") {
  try {
    return localStorage.getItem(runPolicyKey(workspace, scope)) ?? fallback;
  } catch {
    return fallback;
  }
}

export function saveRunPolicy(workspace: string, scope: string, policy: string) {
  try {
    localStorage.setItem(runPolicyKey(workspace, scope), policy);
  } catch {
    return;
  }
}
export function surveyKey(workspace: string, env: string) {
  return siteKey(workspace) + "." + env + ".survey";
}
export async function loadSites(api: ApiClient, workspace: string) {
  const applications = await api.listApplications(workspace);
  const options = (
    await Promise.all(
      applications.map(async (app) =>
        (await api.listEnvironmentRevisions(workspace, app.id))
          .filter((r) => r.lifecycle === "ready")
          .sort((a, b) => b.revision_no - a.revision_no)
          .map((r) => {
            const url = String(r.content.base_url ?? r.content.target_base_url ?? "");
            return {
              id: r.revision_id,
              url,
              label: `${app.logical_key} v${r.revision_no} (${[r.content.network_profile, url].filter(Boolean).join(", ")})`,
            };
          }),
      ),
    )
  ).flat();
  return { applications, options };
}
export function chooseSite(options: { id: string }[], workspace: string, current = "") {
  const wanted = current || localStorage.getItem(siteKey(workspace));
  return (
    options.find((o) => o.id === wanted)?.id ??
    (!wanted && options.length === 1 ? options[0].id : "")
  );
}
