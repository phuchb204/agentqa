# Spec format (JSON) for scripts/vpdraw.py

Run: `python3 scripts/vpdraw.py spec.json out/name --png --svg` → `out/name.svg`, `out/name.png`.
(PNG needs Pillow. Omit flags to write both.) Overlapping nodes are reported on stderr as `WARNING: OVERLAP`.

## Conventions shared by all types
* `"type"`: `usecase | class | activity | state | sequence | communication | package | deployment | erd`.
* **Auto layout**: omit `at` (or set `"layout":"auto"`, optional `"direction":"TB"|"LR"`) and nodes are placed + connectors routed automatically.
* **Notes** (any type): `"notes":[{"id":"n1","text":"...","at":[x,y],"attach":"nodeId"}]` → folded-corner note with dashed anchor line.
* Diagnostics: `OVERLAP`, `EDGE`, `NOTE`, `TEXT`, `LABEL`, `DIAGONAL`, `ZERO` are hard layout errors.
  `CROSSING` and `SHARED` are measured advisories that still require review. See [layout-quality.md](layout-quality.md).
* `layout_engine`: `auto` (default), `native`, `graphviz` for auto class/ERD placement. Dense auto layouts
  compare a bounded set of candidates if local `dot` exists; native is the fallback without it. Explicit
  `graphviz` requires `dot`. `gap_layer` / `gap_node` can set placement gaps; `routing_order: short|long`
  changes routing priority. These change geometry, not the model.
* `line_jumps`: `gap|off`; gap is enabled by default for class, ERD, communication and use case diagrams.
  It clarifies isolated crossings and does not remove their diagnostics.
* `"options"` (optional): `{"ascii": bool, "suffix": "678", "stereotype_style": "ascii"|"guillemet"}`.
  `ascii` strips Vietnamese diacritics from names/texts; `suffix` is appended to every **node name**
  (actor, use case, class, table, participant, boundary/entity), never to messages or guards.
* `"at": [x, y]` is always the **centre** of the node, in pixels (VP 100 % zoom). Canvas size is automatic.
* Node ids are non-empty strings, unique across the diagram; relations/edges refer to them.
  Duplicate IDs are rejected rather than silently overwriting a model element.
* Routing options on any relation/edge: `route: "straight"|"orthogonal"`, `from_side`/`to_side`
  (`left|right|top|bottom`), `from_t`/`to_t` (0‒1 position along that side), `via: [[x,y],...]`.
  Default: simple use-case associations use straight lines if clear; box diagrams use obstacle-aware
  orthogonal routes. Explicit sides/waypoints request orthogonal routing. A `via` list contains required
  waypoints, not permission to emit diagonal end legs. Blocked constraints raise an error.
* Sizes are auto-fitted from text; override with `"size": [w, h]`.

## usecase
```json
{"type":"usecase",
 "system":{"name":"He thong X","box":[x,y,w,h]},          // optional; omit => no boundary (detail diagrams)
 "actors":[{"id":"bd","name":"Ban doc","at":[775,357]}],
 "usecases":[{"id":"u1","name":"Tim kiem tai lieu","at":[328,562],
              "extension_points":["Xem chi tiet"],        // optional compartment
              "size":[110,50]}],                           // optional
 "relations":[
   {"type":"assoc","from":"bd","to":"u1"},
   {"type":"include","from":"u1","to":"u2"},                // arrow ends at the included use case
   {"type":"extend","from":"u3","to":"u1"},                 // arrow ends at the base use case
   {"type":"generalize","from":"child","to":"parent","from_side":"top","to_side":"left"}]}
```
Overview diagrams: boundary `box` is `[x, y, width, height]` enclosing a column of use cases.

## class
```json
{"type":"class",
 "classes":[{"id":"c1","name":"PhieuMuon","at":[770,420],
             "attrs":["-maPhieuMuon : Date"],"ops":["+getDSPhieuMuon()"]}],
 "relations":[{"type":"generalize|aggregation|composition|assoc|dependency|assoc_class|realization|navigable",
               "from":"c1","to":"c2","label":"..","from_mult":"1","to_mult":"0..*"}]}
```
`generalize`: arrow at `to` (parent). `aggregation`/`composition`: diamond at `from` (the whole).
`assoc_class`: dashed line, no head.

## activity
```json
{"type":"activity",
 "nodes":[{"id":"s","kind":"initial","name":"Bat dau","at":[170,30]},
          {"id":"a","name":"Hien thi GD","at":[170,130],"size":[190,50]},     // kind defaults to action
          {"id":"d","kind":"decision","at":[170,200]},
          {"id":"c","kind":"container","name":"Xử lý tại x.jsp","children":[{...action nodes...}]},
          {"id":"e","kind":"final","name":"Ket thuc","at":[170,500]}],
 "edges":[{"from":"s","to":"a"},{"from":"a","to":"e","guard":"click vao mot tai lieu"}]}
```
Container size = bounding box of its children + padding (override with `size` + `at`). Kinds: `initial, final, action, decision, fork, join, container`.

## sequence
```json
{"type":"sequence","numbered":true,
 "participants":[{"id":"bd","name":"Ban doc","kind":"actor"},          // actor|boundary|control|entity|object
                 {"id":"gd","name":"GDTimTaiLieu","kind":"boundary"}],
 "messages":[{"from":"bd","to":"gd","text":"click chon menu"},         // kind: call (default) | return | self (auto when from==to)
             {"from":"gd","to":"bd","text":"hien thi","kind":"return"}]}
```
Columns, lifelines, activation bars and message y-positions are automatic. Participant `activation`: `auto|full|none`.
Optional `gap` (column spacing, minimum 130, default 170). Long header names wrap to fit the column.

## communication
```json
{"type":"communication",
 "nodes":[{"id":"bd","name":"Ban doc","kind":"actor","at":[560,60]},
          {"id":"gd","name":"GDTimTaiLieu","kind":"boundary","at":[400,250]}],   // actor|boundary|control|entity
 "links":[{"a":"bd","b":"gd","messages":[{"text":"4: nhap ten tai lieu"},{"text":"3: hien thi","dir":"back"}]}]}
```
Message `dir`: `fwd` (a→b, default) or `back`. A link with `a == b` draws a self-loop.
Write the number into the text yourself (`"4: ..."`).
Repeated links for the same pair share one physical connector while retaining all messages and their
directions. `t` is a preferred caption position; it can shift to avoid collisions. Diagram `routing` can be
`straight|orthogonal`; the default is orthogonal for more than four objects, otherwise straight where clear.

## Export and geometry review

```text
python scripts/vpdraw.py spec.json output/name --png --svg --strict --quality-json output/name.quality.json --resolved-spec output/name.layout.json
```

The output directory is created automatically. `--strict` returns 2 for hard diagnostics, but keeps the
artifacts for inspection; crossing/shared-route advisories are still reported. `--resolved-spec` saves
selected coordinates and uses `layout: manual` for reproducible editing. `--relayout` explicitly discards
old node positions and connector geometry, retaining names, members, messages and relation semantics.

## package
```json
{"type":"package",
 "packages":[{"id":"view","name":"view","at":[480,100],"size":[960,190],"children":[
                {"id":"p1","name":"bandoc","at":[130,110],"size":[116,52]}]},   // children use absolute coords
             {"id":"dao","name":"dao","at":[450,360],"size":[168,106]}],
 "relations":[{"from":"view","to":"dao"}]}                                        // type: dependency => dashed arrow
```

## erd
```json
{"type":"erd",
 "tables":[{"id":"bd","name":"tblBanDoc","at":[230,250],"columns":[
            {"name":"maBanDoc","type":"integer(10)","pk":true},
            {"name":"tblThanhVienid","type":"integer(10)","fk":true},
            {"name":"sdt","type":"varchar(255)","unique":true}]}],
 "relations":[{"from":"bd","to":"pm","from_card":"one","to_card":"zero_many"}]}
```
Cardinality values: `one, one_only, zero_one, one_many, zero_many`. PK columns are listed first automatically.


---
# Extensions

## usecase (extra)
* Several boundaries: `"systems":[{"id":"s1","name":"..."}]` and `"system":"s1"` on each use case.
* System actor (box with `<<system>>`): `{"id":"pay","name":"Cong thanh toan","kind":"system","side":"right"}`.
* Auto layout: actor `side`: `left|right|top` (optional); `system.cols` = number of use case columns.
  Without `system`/`systems` the diagram is laid out left→right with no boundary (detail style).

## class (extra)
* `kind`: `class` | `abstract` (italic name) | `interface` (`<<interface>>`) | `enum` (`<<enumeration>>`, use `literals`);
  any class may have `"stereotype":"entity"`.
* Member prefixes: `"*+draw()"` = italic (abstract), `"_+count()"` = underlined (static).
* Relation ends: `from_mult`, `to_mult`, `from_role`, `to_role` (multiplicity on one side of the line, role on the other).

## sequence (extra)
* Message `kind`: `call` | `return` | `async` (open head) | `self` | `create` (target header drops to this row) |
  `destroy` (X on target lifeline) | `ref` (`{"kind":"ref","over":["a","b"],"text":"Dang nhap"}`).
* Combined fragments (indices = 1-based position in `messages`):
  `"fragments":[{"op":"alt","from":3,"to":7,"operands":[{"guard":"[found]","start":3},{"guard":"[else]","start":6}]}]`
  (`op`: alt, opt, loop, par, break, critical, neg). Fragments may be nested.

## activity (extra)
* Kinds: `action, initial, final, flow_final, decision, merge, fork, join, object, send_signal, receive_signal, container`.
* Swimlanes: `"lanes":[{"id":"l1","name":"Ban doc"}]` + `"lane":"l1"` on nodes (vertical lanes; auto layout assigns x per lane).
* Object node: `{"kind":"object","name":"PhieuMuon","state":"da tao"}`.

## state (new)
```json
{"type":"state",
 "states":[{"id":"s0","kind":"initial"},
           {"id":"idle","name":"Idle"},
           {"id":"auth","name":"Auth","entry":"check()","do":"wait()","exit":"clear()"},
           {"id":"in","name":"LoggedIn","children":[{"id":"h","name":"Home"},{"id":"hist","kind":"history"}]},
           {"id":"par","name":"Playing","regions":[[{"id":"a","name":"Video"}],[{"id":"b","name":"Audio"}]]},
           {"id":"ch","kind":"choice"},{"id":"e","kind":"final"}],
 "transitions":[{"from":"idle","to":"auth","event":"submit","guard":"valid","action":"send()"},
                {"from":"idle","to":"idle","event":"cancel"}]}
```
Kinds: state (default), initial, final, choice, junction, history, deep_history, fork, join. `children` = composite
state; `regions` = concurrent regions separated by dashed lines. Transition label = `event [guard] / action`
(or explicit `label`). A transition with `from == to` draws a self-loop on the right side.

## deployment (new)
```json
{"type":"deployment",
 "nodes":[{"id":"srv","name":"Server","kind":"device|execution_environment|node","stereotype":"optional",
           "children":[{"id":"c","kind":"component","name":"Tomcat"},{"id":"w","kind":"artifact","name":"app.war"}]}],
 "links":[{"from":"cl","to":"srv","label":"<<HTTP>>"},{"from":"a","to":"b","type":"dependency"}]}
```

## erd (extra)
* Identifying relationship (solid line): `"identifying": true`.
* Many-to-many helper: `{"type":"many_to_many","from":"sv","to":"mh","via":{"name":"tblDangKy","columns":[{"name":"diem","type":"float(10)"}]}}`
  creates the junction table (composite PK/FK columns named `<table><pk>`) and two identifying relations.
* View: `{"id":"v","name":"vwX","kind":"view","columns":[...]}`. Cardinality `"none"` draws no end symbol.


## Additions (second round)
* **activity**: `"lane_dir":"horizontal"` = rows instead of columns (flow left→right, rotated lane titles);
  node kind `ref` (`{"kind":"ref","name":"Dang nhap"}`) = interaction use, for interaction-overview style diagrams.
* **state**: entry/exit points on a composite's border: `{"id":"e","kind":"entry_point|exit_point","of":"compositeId","side":"top|bottom|left|right","t":0.5,"name":"vao"}`
  (no `at` needed; transitions leaving/entering them are routed inwards/outwards automatically).
  Submachine state: `{"id":"s","name":"Dang nhap","submachine":"LuongDangNhap"}` → label `name : submachine` + linked-boxes icon.
* **usecase** (no `system`/`systems`): auto layout = actors left, included use cases above their base, extending use cases to the
  right, parent use case (generalization target) left of its child.
* **timing** (new):
```json
{"type":"timing","duration":100,"tick":10,"scale":6,
 "lifelines":[{"id":"cl","name":"Trinh duyet","states":["Cho","Gui","Nhan"],"changes":[[0,"Cho"],[15,"Gui"],[30,"Cho"]]}],
 "messages":[{"from":"cl","at":15,"to":"sv","to_at":32,"text":"yeu cau"}]}
```
  One row per lifeline (blue name cell, states top→bottom, step line), time axis at the bottom, messages as open arrows
  between the state levels at the given times.
