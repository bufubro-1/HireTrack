# Requirements Analysis Models

**6 November 2026 — AWS-DOC-01:** Updated data/DFD sources describe private
object storage as a capability; AWS service selection and upload-contract
adaptation remain open in the [transition record](../architecture/AWS_TRANSITION.md).
The existing rendered SVGs and the dated analysis report retain the October
GCS snapshot and have not been regenerated for this documentation change.
Do not use them as current AWS architecture or deployment evidence. Regenerate
and visually review exports before a new course submission; historical course
records are preserved.

The [Requirement Analysis Report](../CMPE331/REQUIREMENTS_ANALYSIS_REPORT.md) gathers the English-language analysis deliverable and embeds rendered SVG diagrams and UI wireframes. Editable PlantUML blocks in the model files and [Salt wireframe source](frontend/UI_WIREFRAMES.puml) are the source of truth; [render_diagrams.sh](render_diagrams.sh) regenerates the SVGs with `PLANTUML_JAR=/path/to/plantuml.jar bash docs/analysis/render_diagrams.sh`. The jar is a local build tool, not committed.

## Data models

- [Domain model](data/DOMAIN_MODEL.md)
- [Preliminary E-R model](data/ER_MODEL.md)

## Behavioral models

- [Context DFD](behavior/CONTEXT.md)
- [Level-1 DFD](behavior/LEVEL_1.md)
- [UC-01 — Create and publish a job requisition](behavior/UC-01.md)
- [UC-02 — Submit an application and PDF resume](behavior/UC-02.md)
- [UC-03 — View an AI-assisted assessment](behavior/UC-03.md)
- [UC-04 — Perform a human-controlled pipeline transition](behavior/UC-04.md)
- [UC-05 — Assign an interviewer and submit a scorecard](behavior/UC-05.md)
- [UC-06 — Filter applications within authorized scope](behavior/UC-06.md)
- [UC-07 — Administer users and role assignments](behavior/UC-07.md)
- [UC-08 — Send a status-change notification](behavior/UC-08.md)

These are Data Flow Diagrams: arrows label data, not step order; validation and failure behavior is explained in each companion model and the use-case definitions. The [rendered SVGs](rendered/) and UI mockups are embedded in the single analysis report.
