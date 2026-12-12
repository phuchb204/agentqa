# Visual Paradigm look — measured style guide

Tokens below target the supplied VP exports (gallery/*.png), not every theme/version of VP.
Keep the visual language consistent and check the relevant reference image. Layout quality and
text fit require separate review; matching the colours does not certify either.

## Global tokens (scripts/vp/style.py)
| Token | Value | Used for |
|---|---|---|
| BLUE | `#7ACFF5` | every UML shape: use case, class, activity node/container, package, robustness circle, actor head, activation bar, system boundary |
| ORANGE | `#F5B67A` | database/ERD tables **only** |
| SEP | `#FFFFAE` | pale-yellow separators between ERD rows |
| Lines/text | `#000000` | all outlines, connectors, text |
| Canvas | `#FFFFFF` | no frame, no title, no legend, no watermark |
| Stroke | 1 px (header rule of ERD table 1.2) | |
| Font | Arial/Helvetica 11 px; bold for class names, container titles, "extension points"; italic for FK columns | |
| Effects | none: no shadow, no gradient, no opacity | |

Rule of thumb: UML = blue, database = orange. Never mix the two colours in one diagram.

## Naming conventions found in the source documents
* Analysis-phase diagrams (use case, communication, sequence, entity classes): names **without
  diacritics** ("Dang nhap", "Hien thi GD trang chu") and a **personal suffix** on every node name
  ("Ban doc 678", "GDTrangChu678"). Use `options: {"ascii": true, "suffix": " 678"}` (use cases/actors
  have a space before the suffix, class/boundary/entity/table names do not).
* Design-phase diagrams (activity with containers, class diagram with JSP/DAO) keep Vietnamese
  diacritics: "Xử lý tại gdTrangChu678.jsp", "Nhận thông tin bạn đọc".
* Always ask/inherit the user's convention; default to ascii+suffix **off** if unknown.
* Class attributes: `-name : Type` (private `-`, public `+`), camelCase. Operations `+getX() : Type`.
* Boundary class prefix `GD...`, control/DAO `...DAO`, entity = domain class. Table names `tblXxx`.
* Stereotypes: `<<Include>>` / `<<Extend>>` (ASCII double angle brackets, capitalised) — set
  `options.stereotype_style = "guillemet"` for «include».
* Initial node label "Bat dau", final node label "Ket thuc" (under the symbol).
* Messages numbered `n: text`, calls = "goi", replies = "tra ve" / "hien thi".
* Guard / transition text in square brackets: `[click vao mot tai lieu]`.

## Use case diagram (gallery/usecase_*.png)
* **Actor**: stick figure, head circle r≈7.5 filled BLUE, arms ±14 px, legs ±11 px; name centred
  *below*, regular 11 px. Lines attach to the bounding box of figure+label.
* **Use case**: ellipse ≈ 98×46 (grows with text, text wraps to ≤2 lines, centred), BLUE fill, black 1 px outline.
* **System boundary** (overview only): plain rectangle, BLUE fill, black outline, system name regular,
  top-centre, 11 px. Use cases sit *inside* in one or two columns; actors *outside* (left/right/top).
  Detail diagrams (one feature) have **no boundary**.
* **Association**: plain black line, no arrowheads, straight from actor to ellipse edge.
* **Generalization**: solid line + hollow white triangle at the parent. Actor↔actor uses right-angle
  routes (up/left then over), e.g. child leaves from head level, enters parent's side at arm height.
  Several children may share one vertical trunk.
* **Include**: dashed line, open V arrowhead at the *included* use case, label `<<Include>>`
  beside the middle of the line (right of vertical lines, above horizontal lines).
* **Extend**: same dashed open arrow pointing from the *extension* to the *base*, label `<<Extend>>`.
* **Extension points**: base use case grows taller; a horizontal rule across the lower part, bold
  "extension points" under the rule, each point listed below in regular text.
* Overview layout: a tall narrow boundary, ellipses stacked in one column (~62 px pitch), actors
  grouped near their use cases; generalizations drawn first on the outside.
* Detail layout: flows left→right: actors left, main use case centre, included use case *above* it,
  extending use case to the *right* of it.

## Class diagram (gallery/class_*.png)
* Rectangle, BLUE, 1 px black. Name: **bold, centred**, in a header compartment (~18 px) closed by a
  horizontal rule. Attributes left-aligned (3 px inset), 13.5 px line pitch.
* Operations in a 3rd compartment separated by a rule **only if the class has operations**.
  Boxes keep ~14 px of empty space at the bottom (VP default) — do not shrink-wrap.
* Associations plain lines; generalization hollow triangle at parent; aggregation hollow diamond at
  the whole; association-class links dashed without arrowhead; lines are straight/orthogonal,
  never curved. Layout: controllers/boundaries on top row, entities below, inheritance chains vertical.

## Activity / state diagram (gallery/activity_*.png)
* Action: rounded rectangle (r≈13) BLUE, text near the **top** centre when the box is tall.
* Initial: filled black circle r=9 with label under it; edge starts below the label. Final: ring
  (white, r=9) + black dot r=5.5 with label under it.
* Edges: 1 px line + open V arrowhead; guards `[..]` 10.5 px beside the line.
* Containers (design phase): large rounded BLUE rectangle with **bold left-aligned title** at top-left,
  containing action nodes; edges cross container borders freely.

## Communication diagram (gallery/communication.png)
* Icons: boundary = vertical bar + stub + circle; entity = circle on a horizontal line;
  actor = stick figure. Name under each icon.
* Links = plain black lines between icons. Each message = text `n: label` on one side of the link and
  a separate **solid black triangle** on the other side, pointing in the message direction.
* Self message: rectangular loop under the entity, returning below its label.

## Sequence diagram (gallery/sequence.png)
* Header row: actor, boundary, control, entity icons with names under them.
* Dashed black lifelines; BLUE activation bars 12 px wide, black outline; actor bar spans the entire diagram.
* Call = solid line + **solid black triangle**; return = dashed line + open V; label above the arrow
  `n: text`; self call = small rectangle loop on the right with label to its right.
* Evenly spaced columns (≥150 px), 50–55 px between messages.

## Package diagram (gallery/package.png)
* Folder shape: small tab top-left (BLUE), body BLUE, name centred at the top of the body, 10.5 px,
  no bold. Outer package has a wide tab; nested packages small tabs. Dependencies/links = plain lines
  between package bodies.

## ERD (gallery/erd_orange.png)
* Table: rounded rectangle (r≈9) ORANGE, 1 px black. Header = table name centred (regular), closed
  by a black rule. Rows 17 px, separated by 1 px SEP (`#FFFFAE`) lines.
* PK row first: gold key icon, **bold** name and type, red bold `U` at the right edge.
  Unique columns also get the red `U`. FK columns: green-arrow/column icon, *italic* name and type,
  named `<parentTable><parentPk>` (e.g. `tblBanDocmaBanDoc`). Plain columns: blue column icon.
* Columns are aligned: icon | name | type. 14 px free space below the last row.
* Relationships: dashed black line (dash 4/3), right-angle routes, no arrowheads. Ends:
  `one` = one bar; `one_only` = two bars; `zero_one` = bar+circle; `zero_many` = crow's foot + circle;
  `one_many` = crow's foot + bar. Parent side is usually `one`, child side `zero_many`.
* Layout: parents near the centre, detail tables around them; keep ≥ 70 px between tables.

## Connector layout and isolated crossings

The shared router uses measured boxes, separate ports and obstacle-aware orthogonal paths. It can
share a deliberate generalization trunk only for the same parent and compatible relationship type.
Independent associations/FK routes stay separate. Explicit sides and waypoints remain constraints.

Dense class/ERD auto placement may compare native and local Graphviz candidates. Inspect the selected
image, not just node ranks. Long names wrap without shrinking the font, and sequence headers can use
multiple lines. See [layout-quality.md](layout-quality.md) for the acceptance process.

For an isolated retained crossing, `line_jumps: "gap"` can distinguish the connectors; it does not
change their geometry metrics. VP's documented line-jump choices include Off, Arc, Gap and Square:
[official VP guide](https://www.visual-paradigm.com/support/documents/vpuserguide/1283/33/6322_settinglinej.html).


---
# NOT calibrated against real VP exports (standard UML + VP defaults from memory)

The elements below were not present in the source documents. They are drawn with the same tokens (blue UML, 1 px
black, 11 px Arial) but their exact proportions are best guesses. Compare with real VP output and adjust.

* **State machine**: state = rounded rectangle (r 12) BLUE, name centred (regular); if entry/do/exit exist, a rule under the
  name and `entry / x` lines left-aligned. Composite state = same shape with name on top + rule, children inside; regions
  separated by dashed rules. Choice = small BLUE diamond; junction = small black dot; history = BLUE circle with `H`/`H*`.
  Transition = line + open V arrow, label `event [guard] / action` 10.5 px. Self-transition = small loop on the right side.
* **Deployment**: node = 3-D box (front, top and right faces all BLUE, 12 px depth); `<<device>>` / `<<execution environment>>`
  line above a bold name; component = rectangle with two small tabs on the left edge; artifact = folded-corner page with
  `<<artifact>>`; communication path = plain line with label; dependency = dashed open arrow.
* **Swimlane**: header cell BLUE with bold name, body white with 1 px black borders, vertical lanes.
* **Activity extras**: object node = BLUE rectangle (name, optional `[state]`); send signal = convex pentagon, receive signal =
  concave pentagon; flow final = ring with X; decision/merge = BLUE diamond; fork/join = black bar.
* **Combined fragments**: transparent rectangle, pentagon tag top-left (white, bold operator), `[guard]` next to the tag,
  dashed rule between operands; `ref` = white rectangle with tag. Create message = dashed open arrow with `<<create>>` and the
  target header lowered to that row; destroy = X on the lifeline.
* **Class extras**: `<<interface>>` / `<<enumeration>>` regular line above the bold name; abstract class = bold italic name.
* **Notes**: pale-yellow (`NOTE_FILL` = `#FFFFCC`) rectangle with folded top-right corner, dashed anchor line without arrowhead.
* **ERD extras**: view = orange table with `<<view>>` line, no key icons; identifying relation = solid line; junction table
  PK/FK columns = key icon + bold italic.
* **Horizontal swimlane**: blue header column on the left with the lane name rotated 90° (bold), body white, 1 px borders.
* **State entry/exit points**: white circle r 6 on the composite border (exit point has an X), name beside it.
  **Submachine state**: normal state with `name : Submachine` and a small icon of two linked boxes bottom-right.
* **Interaction use (`ref`) node**: white rectangle with pentagon `ref` tag top-left, name centred.
* **Timing diagram**: blue name cell per lifeline, white row with black border, state names right-aligned left of the row,
  1.5 px step line, dotted separators between state levels, time axis with ticks at the bottom, messages as open arrows.
