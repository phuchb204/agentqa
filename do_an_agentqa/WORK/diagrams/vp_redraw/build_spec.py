"""Chuyen 43 spec week9 (dinh dang cu) sang spec cua skill vp-diagram.

Doc:  ../vp_spec_week9/*.json
Xuat: spec.json (mot project .vpp gom 43 biu do)
      spec.<ten>.json (tung biu do, de doi chieu)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT.parent / "vp_spec_week9"
OUT = ROOT

# stem -> (so hinh, tieu de ngan)
CAPTIONS: dict[str, tuple[str, str]] = {
    "h1_1_quy_trinh_kiem_thu": ("1.1", "Vị trí kiểm thử E2E trong quy trình phát triển phần mềm"),
    "h1_2_kien_truc_moi": ("1.2", "Kiến trúc giải pháp AgentQA"),
    "h2_2_react": ("2.2", "Vòng lặp ReAct - suy luận xen kẽ hành động"),
    "h2_3_vong_lap_agentqa": ("2.3", "Vòng lặp quan sát - quyết định - hành động - kiểm chứng"),
    "h2_4_cascade_moi": ("2.4", "Luồng fan-out và cascade Jev - LLM"),
    "h3_1_usecase": ("3.1", "Sơ đồ ca sử dụng của nền tảng AgentQA"),
    "h3_2_architecture": ("3.2", "Kiến trúc tổng thể nền tảng AgentQA"),
    "h3_80_deploy": ("3.2a", "Sơ đồ triển khai nền tảng AgentQA"),
    "h3_3_class_overall": ("3.3", "Biểu đồ lớp tổng thể nền tảng AgentQA"),
    "h3_50_class_design": ("3.3a", "Biểu đồ lớp thực thể pha thiết kế"),
    "h3_51_erd": ("3.3b", "Sơ đồ CSDL nền tảng AgentQA"),
    "h3_10_state_run": ("3.4", "Sơ đồ trạng thái vòng đời một lần chạy"),
    "h3_uc01_class": ("3.5", "Biểu đồ lớp chức năng tác giả ca (UC-01)"),
    "h3_uc01_act": ("3.6", "Sơ đồ hoạt động UC-01"),
    "h3_uc02_class": ("3.7", "Biểu đồ lớp chức năng chạy ca (UC-02)"),
    "h3_uc02_verify_class": ("3.7a", "Các lớp kiểm chứng, áp gate và lưu trace (UC-02)"),
    "h3_uc02_act": ("3.8", "Sơ đồ hoạt động UC-02"),
    "h3_1b_uc02_detail": ("3.8a", "Sơ đồ ca sử dụng chi tiết UC-02"),
    "h3_20_state_uc02": ("3.8b", "Sơ đồ trạng thái UC-02"),
    "h3_30_comm_uc02": ("3.8c", "Sơ đồ giao tiếp phân tích UC-02"),
    "h3_60_classdes_uc02": ("3.8d", "Biểu đồ lớp thiết kế UC-02 (có DAO)"),
    "h3_70_seqdes_uc02": ("3.8e", "Sơ đồ tuần tự thiết kế UC-02"),
    "h3_uc03_class": ("3.9", "Biểu đồ lớp chức năng xem bản ghi và vật chứng (UC-03)"),
    "h3_uc03_act": ("3.10", "Sơ đồ hoạt động UC-03"),
    "h3_uc04_class": ("3.11", "Biểu đồ lớp chức năng cấu hình chính sách và quan sát (UC-04)"),
    "h3_uc04_act": ("3.12", "Sơ đồ hoạt động UC-04"),
    "h3_1c_uc04_detail": ("3.12a", "Sơ đồ ca sử dụng chi tiết UC-04"),
    "h3_21_state_uc04": ("3.12b", "Sơ đồ trạng thái UC-04"),
    "h3_31_comm_uc04": ("3.12c", "Sơ đồ giao tiếp phân tích UC-04"),
    "h3_61_classdes_uc04": ("3.12d", "Biểu đồ lớp thiết kế UC-04 (có DAO)"),
    "h3_71_seqdes_uc04": ("3.12e", "Sơ đồ tuần tự thiết kế UC-04"),
    "h3_uc05_class": ("3.13", "Biểu đồ lớp chức năng sinh biến thể và đánh giá phục hồi (UC-05)"),
    "h3_uc05_eval_class": ("3.13a", "Các lớp đánh giá phục hồi và oracle (UC-05)"),
    "h3_uc05_act": ("3.14", "Sơ đồ hoạt động UC-05"),
    "h3_1d_uc05_detail": ("3.14a", "Sơ đồ ca sử dụng chi tiết UC-05"),
    "h3_22_state_uc05": ("3.14b", "Sơ đồ trạng thái UC-05"),
    "h3_32_comm_uc05": ("3.14c", "Sơ đồ giao tiếp phân tích UC-05"),
    "h3_62_classdes_uc05": ("3.14d", "Biểu đồ lớp thiết kế UC-05 (có DAO)"),
    "h3_72_seqdes_uc05": ("3.14e", "Sơ đồ tuần tự thiết kế UC-05"),
    "h3_uc06_class": ("3.15", "Biểu đồ lớp chức năng chạy ma trận thí nghiệm (UC-06)"),
    "h3_uc06_act": ("3.16", "Sơ đồ hoạt động UC-06"),
    "h3_uc07_class": ("3.17", "Biểu đồ lớp chức năng phân tích và recompute bundle (UC-07)"),
    "h3_uc07_act": ("3.18", "Sơ đồ hoạt động UC-07"),
}

ORDER = list(CAPTIONS)


def split_top(text: str, sep: str = ",") -> list[str]:
    out, buf, depth = [], [], 0
    for ch in text:
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if buf:
        out.append("".join(buf))
    return [x.strip() for x in out if x.strip()]


def parse_attr(text: str) -> dict:
    text = text.strip()
    vis = text[0] if text and text[0] in "+-#" else "-"
    body = text[1:].strip() if text and text[0] in "+-#" else text
    if ":" in body:
        name, typ = body.split(":", 1)
        return {"name": name.strip(), "type": typ.strip(), "visibility": vis}
    return {"name": body.strip(), "visibility": vis}


def parse_op(text: str) -> dict:
    text = text.strip()
    vis = text[0] if text and text[0] in "+-#" else "+"
    body = text[1:].strip() if text and text[0] in "+-#" else text
    ret = ""
    if "(" not in body:
        return {"name": body, "visibility": vis, "params": []}
    name, rest = body.split("(", 1)
    if ")" in rest:
        inside, after = rest.split(")", 1)
        after = after.strip()
        if after.startswith(":"):
            ret = after[1:].strip()
    else:
        inside = rest
    params = []
    for p in split_top(inside):
        if ":" in p:
            pn, pt = p.split(":", 1)
            params.append({"name": pn.strip(), "type": pt.strip()})
        else:
            params.append({"name": p})
    return {"name": name.strip(), "visibility": vis, "returnType": ret, "params": params}


def centered(at: list[float], size: tuple[float, float]) -> tuple[int, int]:
    return int(round(at[0] - size[0] / 2)), int(round(at[1] - size[1] / 2))


# ------------------------------------------------------------------ activity

ACT_KIND = {"initial": "start", "final": "end", "decision": "decision",
            "action": "action", "object": "object", "fork": "fork",
            "join": "join", "merge": "merge", "start": "start", "end": "end"}

ACT_DEFAULT = {"start": (30, 30), "end": (34, 34), "decision": (70, 70),
               "action": (190, 60), "object": (180, 55)}


def conv_activity(s: dict) -> dict:
    nodes_out = []
    for n in s["nodes"]:
        kind = ACT_KIND.get(n.get("kind", "action"), "action")
        w, h = ACT_DEFAULT.get(kind, (190, 60))
        if n.get("size"):
            w, h = int(n["size"][0]), int(n["size"][1])
        item = {"id": n["id"], "kind": kind}
        if kind not in ("start", "end") and n.get("name"):
            item["name"] = n["name"]
        if n.get("at"):
            item["x"], item["y"] = centered(n["at"], (w, h))
            item["w"], item["h"] = w, h
        nodes_out.append(item)
    flows = []
    for e in s.get("edges", []):
        f = {"from": e["from"], "to": e["to"]}
        guard = (e.get("guard") or "").strip()
        if guard.startswith("[") and guard.endswith("]"):
            guard = guard[1:-1]
        if guard:
            f["name"] = guard
        flows.append(f)
    return {"type": "activity", "nodes": nodes_out, "flows": flows}


# --------------------------------------------------------------------- state

def conv_state(s: dict) -> dict:
    out = []
    for st in s["states"]:
        kind = st.get("kind", "state")
        kind = {"initial": "start", "final": "end"}.get(kind, kind)
        w, h = (30, 30) if kind == "start" else (34, 34) if kind == "end" else (190, 70)
        if st.get("size"):
            w, h = int(st["size"][0]), int(st["size"][1])
        item = {"id": st["id"], "kind": kind}
        if kind == "state":
            item["name"] = st.get("name", st["id"])
        if st.get("at"):
            item["x"], item["y"] = centered(st["at"], (w, h))
            item["w"], item["h"] = w, h
        out.append(item)
    trans = []
    for t in s.get("transitions", []):
        item = {"from": t["from"], "to": t["to"]}
        ev = (t.get("event") or t.get("name") or "").strip()
        if ev:
            item["name"] = ev
        # Khong truyen waypoint cu: VP tu route lai theo kich thuoc that.
        trans.append(item)
    return {"type": "state", "states": out, "transitions": trans}


# ------------------------------------------------------------------- usecase

def conv_usecase(s: dict, auto: bool) -> dict:
    d: dict = {"type": "usecase"}
    sys_in = s.get("system")
    if sys_in:
        box = sys_in.get("box") or [sys_in.get("x"), sys_in.get("y"), sys_in.get("w"), sys_in.get("h")]
        d["system"] = {"name": sys_in.get("name", "Hệ thống"),
                       "x": int(box[0]), "y": int(box[1]), "w": int(box[2]), "h": int(box[3])}
    else:
        d["system"] = {"none": True}
        d["systemName"] = ""

    actors = []
    for a in s.get("actors", []):
        item = {"id": a["id"], "name": a["name"]}
        if not auto and a.get("at"):
            item["x"], item["y"] = centered(a["at"], (80, 100))
            item["w"], item["h"] = 80, 100
        actors.append(item)
    ucs = []
    for u in s.get("usecases", []):
        w, h = (int(u["size"][0]), int(u["size"][1])) if u.get("size") else (125, 62)
        item = {"id": u["id"], "name": u["name"]}
        if not auto and u.get("at"):
            item["x"], item["y"] = centered(u["at"], (w, h))
            item["w"], item["h"] = w, h
        ucs.append(item)
    d["actors"], d["usecases"] = actors, ucs

    rels = []
    for r in s.get("relations", []):
        typ = r.get("type") or "association"
        typ = {"assoc": "association", "generalize": "generalization"}.get(typ, typ)
        item = {"type": typ, "from": r["from"], "to": r["to"]}
        if r.get("navigable"):
            item["navigable"] = True
        if r.get("condition"):
            item["condition"] = r["condition"]
        rels.append(item)
    d["relations"] = rels
    if auto:
        d["layout"] = {"engine": "auto", "maxWidth": 1250, "nodeGap": 46, "layerGap": 62}
    return d


# --------------------------------------------------------------------- class

def tw(text: str) -> int:
    return int(len(str(text)) * 12 * 0.64) + 6


def class_size(c: dict) -> tuple[int, int]:
    texts = [c.get("name", ""), c.get("stereotype", "")]
    for a in c.get("attributes", []):
        texts.append(f"{a.get('visibility','-')} {a.get('name','')} : {a.get('type','')}")
    for o in c.get("operations", []):
        params = ", ".join(f"{x.get('name','')}: {x.get('type','')}" if isinstance(x, dict) else str(x)
                           for x in (o.get("params", []) or []))
        texts.append(f"{o.get('visibility','+')} {o.get('name','')}({params}) : {o.get('returnType','')}")
    w = max(150, min(360, max(tw(t) for t in texts) + 32))
    rows = len(c.get("attributes", [])) + len(c.get("operations", []))
    extra = 16 if c.get("stereotype") or c.get("interface") else 0
    h = max(58, 28 + rows * 18 + 12 + extra)
    return w, h


def rect_overlap(a, b) -> bool:
    return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0]
                or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])


def old_class_centers(stem: str) -> dict:
    p = SRC.parent / "week9" / f"{stem}.layout.json"
    if not p.exists():
        return {}
    s = json.loads(p.read_text(encoding="utf-8"))
    return {c["id"]: c["at"] for c in s.get("classes", []) if c.get("at")}


def conv_class(s: dict, stem: str) -> dict:
    classes = []
    for c in s["classes"]:
        item = {"id": c["id"], "name": c["name"]}
        if c.get("kind") == "enum":
            item["stereotype"] = "enumeration"
            item["attributes"] = [{"name": x, "visibility": "+"} for x in c.get("literals", [])]
        elif c.get("kind") == "interface":
            item["interface"] = True
            item["attributes"] = [parse_attr(a) for a in c.get("attrs", [])]
            item["operations"] = [parse_op(o) for o in c.get("ops", [])]
        else:
            item["attributes"] = [parse_attr(a) for a in c.get("attrs", [])]
            item["operations"] = [parse_op(o) for o in c.get("ops", [])]
        classes.append(item)
    rels = []
    for r in s.get("relations", []):
        typ = r.get("type", "assoc")
        typ = {"assoc": "association"}.get(typ, typ)
        item = {"type": typ, "from": r["from"], "to": r["to"]}
        if r.get("from_mult"):
            item["fromMultiplicity"] = r["from_mult"]
        if r.get("to_mult"):
            item["toMultiplicity"] = r["to_mult"]
        if r.get("toMultiplicity"):
            item["toMultiplicity"] = r["toMultiplicity"]
        if r.get("fromMultiplicity"):
            item["fromMultiplicity"] = r["fromMultiplicity"]
        rels.append(item)

    d = {"type": "class", "mode": "design", "classes": classes, "relations": rels,
         "layout": {"engine": "auto", "maxWidth": 1450, "nodeGap": 55, "layerGap": 80}}

    # Cac so do chuoi ngan duoc xep doc cho de doc tren trang A4.
    if stem in {"h3_60_classdes_uc02", "h3_61_classdes_uc04", "h3_62_classdes_uc05"}:
        y = 30
        for c in classes:
            w, h = class_size(c)
            c["x"], c["y"], c["w"], c["h"] = 60, y, w, h
            y += h + 70
        d["layout"] = {"engine": "manual"}
    elif stem == "h3_uc02_verify_class":
        spots = {"RunWorker": (200, 30), "Verifier": (20, 240),
                 "Gate": (400, 240), "TraceStore": (200, 450)}
        for c in classes:
            w, h = class_size(c)
            x, y = spots.get(c["id"], (60, 30))
            c["x"], c["y"], c["w"], c["h"] = x, y, w, h
        d["layout"] = {"engine": "manual"}
    return d


# ----------------------------------------------------------------- sequence

def conv_sequence(s: dict) -> dict:
    parts = []
    for p in s["participants"]:
        parts.append({"id": p["id"], "name": p["name"], "kind": p.get("kind", "lifeline")})
    msgs = []
    for m in s["messages"]:
        kind = m.get("kind", "call")
        kind = {"call": "sync"}.get(kind, kind)
        msgs.append({"from": m["from"], "to": m["to"], "kind": kind,
                     "name": m.get("text", m.get("name", ""))})
    return {"type": "sequence", "participants": parts, "messages": msgs,
            "layout": {"messageStep": 44, "messageStart": 120, "margin": 60}}


# -------------------------------------------------------------- communication

def conv_comm(s: dict) -> dict:
    actors, objects = [], []
    for n in s["nodes"]:
        kind = n.get("kind", "control")
        if kind == "actor":
            item = {"id": n["id"], "name": n["name"]}
            if n.get("at"):
                item["x"], item["y"] = centered(n["at"], (80, 100))
                item["w"], item["h"] = 80, 100
            actors.append(item)
        else:
            item = {"id": n["id"], "name": n["name"], "stereotype": kind}
            if n.get("at"):
                item["x"], item["y"] = centered(n["at"], (70, 70))
                item["w"], item["h"] = 70, 70
            objects.append(item)

    links, messages = [], []
    seq = 0
    for li, link in enumerate(s.get("links", []), 1):
        a, b = link["a"], link["b"]
        lk = {"id": f"l{li}", "from": a, "to": b}
        if link.get("via"):
            lk["points"] = link["via"]
        links.append(lk)
        for m in link.get("messages", []):
            text = m.get("text", "")
            mt = re.match(r"^\s*(\d+)\s*:\s*(.*)$", text)
            num = int(mt.group(1)) if mt else seq + 1
            name = mt.group(2) if mt else text
            back = m.get("dir") == "back"
            messages.append({"from": b if back else a, "to": a if back else b,
                             "name": name, "kind": "return" if back else "sync",
                             "_n": num, "_i": seq})
            seq += 1
    messages.sort(key=lambda x: (x["_n"], x["_i"]))
    for m in messages:
        m.pop("_n", None)
        m.pop("_i", None)
    # Chua le trai cho nhan message (thuat toan dat nhan ben trai link doc).
    for n in actors + objects:
        if "x" in n:
            n["x"] += 160
    return {"type": "communication", "actors": actors, "objects": objects,
            "links": links, "messages": messages}


# ---------------------------------------------------------------------- ERD

CARD = {"one": "1", "zero_one": "0..1", "zero_many": "0..*", "one_many": "1..*"}


def conv_erd(s: dict) -> dict:
    # Bo cot FK da khai bao; VP tu sinh tu foreignKeys.
    fk_cols = {}
    tables = []
    for t in s["tables"]:
        cols = [c for c in t["columns"] if not c.get("fk")]
        tables.append({"id": t["id"], "name": t["name"],
                       "columns": [{"name": c["name"], "type": c.get("type", "varchar"),
                                    **({"pk": True} if c.get("pk") else {})}
                                   for c in cols]})
        fk_cols[t["id"]] = [c["name"] for c in t["columns"] if c.get("fk")]
    fks = []
    for r in s.get("relations", []):
        # old: from = cha (1), to = con (n) -> new: from = bang chua FK
        child, parent = r["to"], r["from"]
        fk = {"from": child, "to": parent,
              "fromMultiplicity": CARD.get(r.get("to_card", "zero_many"), "0..*"),
              "toMultiplicity": CARD.get(r.get("from_card", "one"), "1"),
              "identifying": False}
        if fk_cols.get(child):
            fk["fromColumn"] = fk_cols[child][0]
        fks.append(fk)
    return {"type": "erd", "tables": tables, "foreignKeys": fks,
            "layout": {"engine": "auto", "maxWidth": 1300, "nodeGap": 70, "layerGap": 90}}


# ----------------------------------------------------------------- deployment

DEPLOY = {
    "dev": (40, 80, 280, 140),
    "code": (60, 130, 240, 46),
    "srv": (380, 60, 340, 190),
    "api": (400, 110, 300, 46),
    "wk": (400, 170, 300, 46),
    "db": (780, 80, 280, 140),
    "pg": (800, 130, 240, 46),
}


def conv_deploy(s: dict) -> dict:
    nodes = []
    for n in s["nodes"]:
        x, y, w, h = DEPLOY.get(n["id"], (40, 40, 300, 150))
        item = {"id": n["id"], "name": n["name"], "kind": n.get("kind", "device"),
                "x": x, "y": y, "w": w, "h": h, "children": []}
        for ch in n.get("children", []):
            cx, cy, cw, chh = DEPLOY.get(ch["id"], (x + 20, y + 50, w - 40, 46))
            item["children"].append({"id": ch["id"], "name": ch["name"],
                                     "kind": ch.get("kind", "component"),
                                     "x": cx, "y": cy, "w": cw, "h": chh})
        nodes.append(item)
    links = [{"from": l["from"], "to": l["to"], **({"label": l["label"]} if l.get("label") else {})}
             for l in s.get("links", [])]
    return {"type": "deployment", "nodes": nodes, "links": links}


# -------------------------------------------------------------------- package

PKG_LAYOUT = {
    "h1_2_kien_truc_moi": {
        "c": (360, 40, 260, 110),
        "m": (80, 220, 220, 120),
        "a": (340, 220, 220, 120),
        "v": (600, 220, 220, 120),
        "p": (340, 400, 300, 140),
    },
    "h3_2_architecture": {
        "ui": (300, 40, 220, 110),
        "api": (300, 190, 220, 110),
        "wk": (300, 340, 220, 110),
        "db": (620, 340, 220, 110),
    },
}


def conv_package(s: dict, stem: str) -> dict:
    lay = PKG_LAYOUT.get(stem, {})
    pkgs = []
    for p in s["packages"]:
        x, y, w, h = lay.get(p["id"], (60, 60, 220, 110))
        item = {"id": p["id"], "name": p["name"], "x": x, "y": y, "w": w, "h": h}
        if p.get("parent"):
            item["parent"] = p["parent"]
        pkgs.append(item)
    rels = [{"type": "dependency", "from": r["from"], "to": r["to"]}
            for r in s.get("relations", [])]
    return {"type": "package", "packages": pkgs, "relations": rels}


# ------------------------------------------------ conceptual activity layouts

DETAIL_UC_LAYOUT = {
    "h3_1b_uc02_detail": {
        "t": (40, 170, 80, 100),
        "u": (230, 160, 150, 62),
        "a": (450, 60, 130, 62),
        "b": (450, 170, 130, 62),
        "c": (450, 280, 130, 62),
    },
    "h3_1c_uc04_detail": {
        "k": (40, 170, 80, 100),
        "u": (230, 160, 150, 62),
        "a": (450, 60, 130, 62),
        "b": (450, 170, 130, 62),
        "c": (450, 280, 130, 62),
    },
    "h3_1d_uc05_detail": {
        "k": (40, 140, 80, 100),
        "b": (40, 300, 80, 100),
        "u": (230, 200, 150, 62),
        "a": (450, 90, 130, 62),
        "b2": (450, 200, 130, 62),
        "c": (450, 310, 130, 62),
    },
}

CONCEPT_ACT_LAYOUT = {
    "h1_1_quy_trinh_kiem_thu": {
        "s": (285, 30), "a1": (205, 90), "a2": (205, 190), "a3": (205, 290),
        "a4": (205, 390), "a5": (205, 490), "e": (283, 600),
    },
    "h2_2_react": {
        "s": (285, 30), "a1": (205, 100), "a2": (205, 220), "a3": (205, 340),
        "e": (283, 470),
    },
    "h2_3_vong_lap_agentqa": {
        "s": (325, 30), "o": (245, 100), "p": (245, 200), "a": (245, 300),
        "d": (305, 400), "v": (245, 500), "e": (323, 610),
    },
    "h2_4_cascade_moi": {
        "s": (325, 30), "a1": (305, 100), "a2": (305, 200),
        "a3": (100, 320), "a4": (510, 320), "e": (393, 460),
    },
}


def conv_concept_activity(s: dict, stem: str) -> dict:
    d = conv_activity(s)
    coords = CONCEPT_ACT_LAYOUT[stem]
    for n in d["nodes"]:
        if n["id"] in coords:
            n["x"], n["y"] = coords[n["id"]]
    return d


def convert(stem: str) -> dict:
    s = json.loads((SRC / f"{stem}.json").read_text(encoding="utf-8"))
    typ = s["type"]
    if typ == "activity":
        if stem in CONCEPT_ACT_LAYOUT:
            d = conv_concept_activity(s, stem)
        else:
            d = conv_activity(s)
    elif typ == "state":
        d = conv_state(s)
    elif typ == "usecase":
        if stem in DETAIL_UC_LAYOUT:
            d = conv_usecase(s, auto=False)
            d["system"] = {"none": True}
            coords = DETAIL_UC_LAYOUT[stem]
            for n in d["actors"] + d["usecases"]:
                if n["id"] in coords:
                    n["x"], n["y"], n["w"], n["h"] = coords[n["id"]]
            d["layout"] = {"engine": "manual"}
        else:
            d = conv_usecase(s, auto=False)
            d["layout"] = {"engine": "manual"}
    elif typ == "class":
        d = conv_class(s, stem)
    elif typ == "sequence":
        d = conv_sequence(s)
    elif typ == "communication":
        d = conv_comm(s)
    elif typ == "erd":
        d = conv_erd(s)
    elif typ == "deployment":
        d = conv_deploy(s)
    elif typ == "package":
        d = conv_package(s, stem)
    else:
        raise SystemExit(f"Khong ho tro {typ} ({stem})")

    num, title = CAPTIONS[stem]
    d["name"] = f"Hình {num} - {title}"
    # tranh trung ten file / ky tu la
    return d


def main() -> None:
    only = None
    if len(sys.argv) > 1:
        only = set(sys.argv[1].split(","))
    stems = [x for x in ORDER if only is None or x in only]
    diagrams = []
    for stem in stems:
        diagrams.append(convert(stem))
        print(f"[ok] {stem} -> {diagrams[-1]['type']}")
    spec = {"project": "AgentQA - Báo cáo tuần 9 (bản vẽ lại bằng Visual Paradigm)",
            "diagrams": diagrams}
    out = OUT / ("spec.json" if only is None else "spec_test.json")
    out.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {out} ({len(diagrams)} diagrams)")


if __name__ == "__main__":
    main()
