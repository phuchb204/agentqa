"""Build one .vpp per figure (43 files) from spec.json.

Vi sao tach tung file: VP tu doi ten phan tu trung trong cung mot project
(Run -> Run2, GDChayCa -> GDChayCa2). Bao cao can ten lop dung tuyet doi,
nen moi hinh la mot project rieng.

Chay:  python build_all_vpp.py
Ket qua: vpp/*.vpp, preview/*.png, specs/*.json, INDEX.md
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SPEC = ROOT / "spec.json"
VPP = ROOT / "vpp"
PREVIEW = ROOT / "preview"
SPECS = ROOT / "specs"
TMP = ROOT / "_build_tmp"
CLI = Path(r"C:\Users\HoangPhuc\.config\opencode\skills\vp-diagram\scripts\vpdiagram.py")


def strip_accents(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFD", text)
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def slug(text: str, limit: int = 72) -> str:
    text = strip_accents(text)
    text = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_")
    return text[:limit].rstrip("_")


def file_stem(fig: str, title: str) -> str:
    return f"Hinh_{fig}_{slug(title)}"


def main() -> None:
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    diagrams = spec["diagrams"]
    for folder in (VPP, PREVIEW, SPECS):
        folder.mkdir(exist_ok=True)
    TMP.mkdir(exist_ok=True)

    rows = []
    ok = 0
    for i, d in enumerate(diagrams, 1):
        name = d["name"]
        m = re.match(r"Hình\s+([0-9.]+[a-z]?)\s*-\s*(.*)", name)
        fig, title = (m.group(1), m.group(2)) if m else (str(i), name)
        fstem = file_stem(fig, title)
        one = {"project": f"AgentQA - {name}", "diagrams": [d]}
        spec_path = SPECS / f"{fstem}.json"
        spec_path.write_text(json.dumps(one, ensure_ascii=False, indent=2), encoding="utf-8")

        out = TMP / f"out_{i:02d}"
        cmd = [sys.executable, str(CLI), "build", str(spec_path), "--out", str(out),
               "--png", "--timeout", "420"]
        print(f"[{i:02d}/{len(diagrams)}] {fig} {title}", flush=True)
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            print("  FAIL:", (r.stderr or r.stdout)[-600:], flush=True)
            rows.append((fig, title, d["type"], fstem, "FAIL"))
            continue
        src_vpp = out / "project.vpp"
        if not src_vpp.exists():
            print("  FAIL: missing project.vpp", flush=True)
            rows.append((fig, title, d["type"], fstem, "FAIL"))
            continue
        shutil.copy2(src_vpp, VPP / f"{fstem}.vpp")
        pngs = sorted((out / "png").glob("*.png"))
        if pngs:
            shutil.copy2(pngs[0], PREVIEW / f"{fstem}.png")
        rows.append((fig, title, d["type"], fstem, "ok"))
        ok += 1

    lines = [
        "# Danh mục file .vpp",
        "",
        "Mỗi hình là một project Visual Paradigm riêng (43 file). Lý do: trong cùng một project, "
        "VP tự đổi tên phần tử trùng (Run → Run2, GDChayCa → GDChayCa2), làm sai tên lớp trên hình.",
        "",
        "| Hình | Loại | File .vpp | Trạng thái |",
        "|---|---|---|---|",
    ]
    for fig, title, typ, fstem, status in rows:
        lines.append(f"| {fig} | {typ} | `vpp/{fstem}.vpp` | {status} |")
    (ROOT / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Done: {ok}/{len(diagrams)} .vpp -> {VPP}")


if __name__ == "__main__":
    main()
