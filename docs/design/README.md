# Software Design Models

**Tracking:** SDD-01 / DEL-01 / [Issue #68](https://github.com/bufubro-1/HireTrack/issues/68).
**Revision:** 14 November 2026; [PR #62 TA feedback](https://github.com/bufubro-1/HireTrack/pull/62#pullrequestreview-5902684086).

Read the [Software Design Report](../CMPE331/SOFTWARE_DESIGN_REPORT.md) for the
technical design. Its contents and figure index link to every view. The
[decision attribution matrix](../decisions.md#sdd-review-01--decision-attribution--14-november-2026)
names domain owners, required approvers and recorded evidence. Ownership alone
does not establish approval; TA approval remains pending.

The package contains **17 diagrams**: two architecture views, seven class/module
views and eight sequence views. Every figure is embedded as a PNG preview with
links to the full-size SVG and editable PlantUML source. UC-01–UC-08 coverage is
8/8 design coverage, not runtime/test acceptance.

## Model Index

| Figures | Folder | Models |
|---|---|---|
| 1–2 | [arch](arch/) | `COMPONENT_ARCHITECTURE`, `TARGET_DEPLOYMENT` |
| 3–5 | [class](class/) | `RECRUITMENT_TYPES`, `AI_PROCESSING_TYPES`, `TARGET_DOMAIN` |
| 6 | [class](class/WORKFLOW_TYPES.puml) | `WORKFLOW_TYPES`: request types, human operations, conditional writes and pending events |
| 7 | [class](class/INTERVIEW_SCORECARD_TYPES.puml) | `INTERVIEW_SCORECARD_TYPES`: assignments, drafts, fixed criteria and submitted versions |
| 8 | [class](class/STORAGE_TYPES.puml) | `STORAGE_TYPES`: protocol, S3 adapter, transfer types and safe storage errors |
| 9 | [class](class/WORKER_TYPES.puml) | `WORKER_TYPES`: worker functions, leases, attempts and extraction dependencies |
| 10–17 | [sequence](sequence/) | `UC-01` through `UC-08` |

[Rendered images](rendered/) contain an SVG and white-background PNG for each
source. Original implementation models describe the 10 November code baseline;
the four added module models inspect verified main `a6dc0c6` from 13 November.
The report links each supplemental module to its exact code revision. Embedded
documents and module functions are explicitly distinguished from Python classes.
Deployment uses the later confirmed Stockholm AWS-REGION-01 selection.

## Reproduce and Check

Use Java, **PlantUML 1.2025.10** from the
[official release](https://github.com/plantuml/plantuml/releases/tag/v1.2025.10)
and `rsvg-convert` (librsvg). Keep the JAR outside the repository. Smetana handles
architecture/class layout; Graphviz is not required. No model source or candidate
data is sent to an online renderer, and no application dependency is added.

From the repository root:

```bash
PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh
python3 docs/design/check_design.py
bash -n docs/design/render_diagrams.sh
git diff --check
```

The renderer checks the pinned tool version and all 17 model sources, generates
SVGs and derives 1800-pixel-wide white-background PNG previews. After changing a
source, regenerate both formats and visually inspect it. The standard-library
Python checker verifies the named sources/SVGs/PNGs, one report embedding per
model, caption order, links/heading anchors, UC/NFR rows and selected decision
values. It does not establish complete UML semantics or runtime correctness.

## Verification and Reading Conventions

[The companion verification record](VERIFICATION.md) preserves historical checks
and records fresh checks for this revision. Historical results are dated; they
are not reused as proof of a new run. GitHub-rendered Markdown has not been
checked until the exact revision is published. PDF layout inspection and Learn
submission require separate evidence.

- `Implemented` refers to static code at the explicitly stated baseline.
- `Target` refers to intended behavior and does not claim runtime integration.
- `Python module` boxes list functions, not methods of invented service classes.
- `Embedded dict` / `MongoDB document` boxes describe stored data shapes.
- Sequence participants describe responsibilities rather than new services.
- AI results assist humans; only authorized humans initiate pipeline transitions.

Historical analysis models, exports and weekly reports remain unchanged.
