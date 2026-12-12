---
name: vp-uml-diagrams
description: Create or improve UML and database diagrams in Visual Paradigm style as editable JSON, SVG and PNG. Use for use case, class, activity/swimlane, state, sequence, communication, timing, package, deployment and ERD diagrams, especially Vietnamese PTTK reports, matching an existing VP example, or untangling crowded connectors. Do not use for unrelated charts, mind maps or cloud architecture illustrations.
---

# VP-style UML and ERD diagrams

Use `scripts/vpdraw.py` so shapes, fonts, markers and both export formats stay consistent.
Do not hand-write replacement SVG. Match the relevant real VP export in `references/gallery/`;
the renderer reproduces a VP style, not every setting or version of VP.

## Workflow

1. **Read the relevant format** in [references/spec-format.md](references/spec-format.md),
   and inspect the matching gallery image and JSON example. Supported types:
   `usecase | class | activity | state | sequence | communication | timing | package | deployment | erd`.
2. **Preserve the model.** Take names, members, messages, directions, cardinalities and relation types
   from the user's source. Inherit their naming convention; default ASCII folding and suffix to off.
   Improve geometry without silently deleting, reversing, merging or renaming model relationships.
3. **Plan the layout before drawing.** Group connected functions or domain families; choose a reading
   direction and keep parallel chains aligned. Use `"layout":"auto"` for a first candidate, or give all
   node centres as `at`. Auto placement replaces all positions; mixed partial positioning is not pinning.
   For a dense graph or a cleanup request, read [references/layout-quality.md](references/layout-quality.md).
4. **Render with diagnostics and an editable result:**

   ```text
   python scripts/vpdraw.py spec.json output/name --png --svg --strict --quality-json output/name.quality.json --resolved-spec output/name.layout.json
   ```

   Use paths appropriate to the environment. The output directory is created automatically.
   `--strict` returns nonzero for hard errors while retaining the artifacts for inspection.
   `CROSSING` and `SHARED` remain reported advisories; exit code zero does not certify readability.
5. **Inspect the PNG, then revise.** Check the whole drawing, difficult junctions at full resolution,
   and the intended document/display size. Compare candidates using both the image and quality report.
   Fix crowded node groups or ports before adding long outside detours. Orthogonal lines alone do not
   make a dense diagram readable. Do not stop because the renderer ran successfully.
6. **Deliver PNG, SVG and the selected JSON.** State any remaining isolated crossing or size limitation.
   Leave original report images/documents intact unless replacement was requested.

For explicitly requested rearrangement of an old spec, `--relayout` discards its old node positions and
connector geometry, keeping semantic fields. Without that flag, manually authored sides, ports and
`via` points are constraints. Do not silently move them to make diagnostics pass.

Requirements: Python 3; Pillow for PNG. SVG and the native layout/router use the standard library.
If local Graphviz `dot` is available, dense class/ERD auto placement compares native placement with
bounded Graphviz candidates. It uses no network service. `layout_engine: "native"` disables Graphviz;
`"graphviz"` explicitly requires it. The default `"auto"` falls back to native when `dot` is absent.
Font lookup supports Arial/Liberation Sans/DejaVu on Windows, Linux and macOS.

## Drawing style

Details: [references/style-guide.md](references/style-guide.md).

- UML shapes: `#7ACFF5`; ERD tables: `#F5B67A`; black 1 px lines/text, white canvas, Arial-like 11 px text.
- No gradients, shadows, decorative titles, legends or outer picture frames. Keep the font readable;
  do not shrink it to fit a dense graph into one sheet.
- Actors: stick figures, blue head, name underneath. Use cases: blue ellipses, fitted text.
- Include/extend: dashed open arrow; include points to the included UC, extend to the base.
  Generalization points to the parent with a hollow triangle.
- Class names bold and centred; attributes/operations in compartments. Composition's filled diamond
  is at the whole (`from`). ERD uses PK/FK styling and crow's-foot cardinalities.
- Sequence/communication use robustness icons where appropriate. Preserve message order and direction.
- Small, separated gap-style line jumps can clarify an isolated crossing; they do not reduce the
  reported crossing count or justify a tangle of routes. `line_jumps: "off"` disables them.
- Inspect markers separately: composition is a solid diamond, aggregation a hollow diamond,
  inheritance a hollow triangle. Gap overlays must never cut into any marker. If another connector
  crosses a marker, move that crossing to a clear part of the line; do not change the relation type.

## Layout defaults and manual corrections

The shared router avoids node interiors, allocates ports, considers existing connectors, searches
free Manhattan corridors, and revisits congested early routes. It retains explicit sides/ports/waypoints.
Aligned endpoints use straight runs; `via` routes stay orthogonal. Invalid or blocked constraints produce
an error instead of a silently broken or missing relationship.
Free facing ports align by actual canvas coordinates even on unequal boxes; simple bidirectional
chains use separate continuous tracks. Explicit ports/via and branching fans retain their constraints.
Compare `bends` and `straight_connectors` in diagnostics as well as collisions: an unobstructed path
should not gain staircase bends merely because box widths differ. Necessary obstacle detours remain valid.

Auto placement groups overview use cases by actor. Eligible generalizations of the same kind and parent
may share a deliberate trunk; unrelated associations/ERD relationships must remain distinguishable.
Communication merges duplicate physical links while keeping every message and its specified direction.
Long identifiers wrap for presentation; their characters are preserved. Sequence headers use multiple
lines when the supplied column gap is narrow.

For manual placement, measure actual boxes rather than assuming fixed widths:

- **Class:** place parents above children in TB, or left in LR. Keep UI/DAO/entity layers and inheritance
  families clear. Put transaction/detail families in parallel columns and shared entities near their users.
- **ERD:** group header/detail tables; keep shared tables near multiple neighbours. Reserve separate
  routes and endpoint markers for independent FK relationships. Allow roughly 70–100 px clear gaps,
  increasing a specific corridor when its connection or label load requires it.
- **Use case:** actors outside an overview boundary, functional groups near their actors, inheritance
  trunks outside associations. Detail diagrams normally omit the boundary; included UCs sit above the
  base and extending UCs to its right. Simple actor associations may stay oblique if clear.
- **Activity/state:** a clear main flow, aligned branches and separate return lanes. Container borders
  may be crossed, while unrelated actions/states and captions remain obstacles.
- **Communication:** arrange the principal interaction chain on a row or column, keep related entities
  near their caller, and leave space for all numbered captions. Avoid a large actor fan with tiny labels.
- **Sequence:** preserve participant/message order. If many participants make the result unreadable at
  its final size, use a larger/landscape view or coordinated continuation views; do not drop lifelines.
- **Package/deployment:** align layers and nested groups; route around unrelated leaf elements.

## Acceptance

- No hard diagnostics: `OVERLAP`, `EDGE`, `NOTE`, `TEXT`, `LABEL`, `DIAGONAL`, `ZERO`.
- No unintended shared connector segments. Do not suppress warnings to improve a score.
- Crossings are minimized and individually understandable; prefer zero. Any retained isolated crossing
  must be clear in the actual PNG, with an appropriate gap where needed, and disclosed.
- No clipped/overflowing text, ambiguous arrowheads, multiplicity piles, or labels detached from their line.
- Check names, member lists, message counts, endpoint directions and cardinalities against the input.
- The picture remains readable at its intended size. A large sharp PNG can still be poor in a report.

## Maintaining and evaluating the skill

Core code: `scripts/vp/`; placement: `layout.py`, `autolayout.py`; routing: `geom.py`, `routing.py`;
captions: `labels.py`; measured diagnostics: `quality.py`; backends: `canvas.py`; tokens: `style.py`.

After a change, run both:

```text
python scripts/test_quality.py
python scripts/selftest.py --out output/regression
```

The first checks routing constraints, text fit, direction preservation, immutability, diagnostics and
round-trip reproducibility. The second exports every example, including dense fixtures, and enforces
hard-error, overlap and crossing budgets saved with those fixtures. An allowed crossing is still listed
and must have a visible line jump; it is not counted as zero. Inspect changed PNGs as well.

Use difficult real inputs to forward-test the complete workflow, keep each revision's measurements and
representative images, and stop only after the acceptance criteria hold and another review finds no
material regression. Passing small samples or editing only this Markdown file is insufficient.

## Calibration and limits

Real VP reference coverage and uncalibrated elements are listed in `references/style-guide.md`.
State/deployment extras, swimlanes, notes, combined fragments, interface/enum variants, timing and some
ERD extensions follow UML plus the shared VP style but were not all measured against original VP exports.
Say so when exact visual equivalence matters. Additional VP screenshots can refine those elements.

Dense layout is heuristic. Auto placement may still need manual grouping or a wider view, particularly
with complex inheritance plus cross-domain relationships. The quality report records the remaining
problems instead of hiding them. Not implemented: composite-structure diagrams, full interaction-overview
frames, arbitrary curved routes or per-element custom colours.
