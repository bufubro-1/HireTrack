# Software Design Models

**Task:** SDD-01 — Software Design Document, course announcement steps 1–5.

**Date:** 10 November 2026. **Status:** AWS-MVP-01 direction accepted by the user;
independent team review and live deployment acceptance pending.

**SDD-D01 update:** The user also accepted the target workflow/roles, fixed
versioned scorecards, version-bound S3 upload, durable jobs/outbox, SES sandbox,
synthetic retention/access policy, canonical audit, fixed AI model IDs and
ECR/CloudWatch/quality choices. [Current design decision](../decisions.md#sdd-d01--accepted-behavior-and-data-design--10-november-2026).
This selects report behavior; it does not change application code or OpenAPI.

**AWS-MVP-01 update:** The user approved one EC2 host in Frankfurt for the
frontend, API and separate worker, public-IP HTTPS, private S3, Parameter Store
SecureString and retained Atlas in GCP Belgium. See the [dated decision](../architecture/AWS_TRANSITION.md#aws-mvp-01--accepted-course-demo-design--10-november-2026).
Implementation/live acceptance and independent team review remain pending.

The [Software Design Report](../CMPE331/SOFTWARE_DESIGN_REPORT.md) explains the
models, requirements, implementation evidence, accepted choices and remaining
review/verification gates. All eight
[use cases](../requirements/USE_CASES.md) have a sequence model: **8/8 = 100%
design coverage**, not implementation or test coverage.

| Folder | Models | Interpretation |
|---|---|---|
| [arch](arch/) | `COMPONENT_ARCHITECTURE`, `TARGET_DEPLOYMENT` | Current components and planned integrations; target AWS capabilities |
| [class](class/) | `RECRUITMENT_TYPES`, `AI_PROCESSING_TYPES`, `TARGET_DOMAIN` | Actual Python types/modules; separately labelled conceptual target entities |
| [sequence](sequence/) | `UC-01` through `UC-08` | Ordered interactions, authorization, failures and implementation status |
| [rendered](rendered/) | Thirteen SVG images | Generated from the corresponding `.puml` sources; embedded in the report |

## Rendering

Use Java and **PlantUML 1.2025.10** from its
[official release](https://github.com/plantuml/plantuml/releases/tag/v1.2025.10).
Keep the JAR outside the repository. Smetana handles architecture/class layout;
Graphviz is not required. Rendering is local: no source or candidate data is
sent to an online diagram service. No application dependency changes are needed.

From the repository root:

```bash
PLANTUML_JAR=/tmp/hiretrack-plantuml-1.2025.10.jar bash docs/design/render_diagrams.sh
python3 docs/design/check_design.py
git diff --check
```

The script checks the tool version and every source before exporting SVGs.
The Python checker uses only the standard library to verify local links,
the thirteen source/image/report matches, UC/NFR table coverage and the selected
AWS-MVP-01 values across the report and dated decision records.
After changing a source, regenerate its image and visually inspect the layout.
Future PDF export must embed the diagram images, rather than replacing them
with artifact links. PDF export and submission are a separate task.
Use a white page background when rasterizing SVGs; for example,
`rsvg-convert --background-color white -o preview.png diagram.svg`.

## Reading conventions

- `Implemented` refers to inspected code at the report's baseline commit, not
  live staging verification or fresh runtime-test results.
- `Target` identifies required behavior not integrated into the running API.
- `OPEN` identifies an owner decision; a diagram never grants team approval.
- Sequence participants such as “workflow operation” describe responsibilities,
  not new classes, services, HTTP endpoints, or deployed infrastructure.
- Current GCS upload headers and generations remain a retained contract draft.
  Provider-neutral storage arrows do not silently convert that contract to AWS.

Historical analysis models, exports, and reports remain unchanged. DFDs explain
data movement; these sequence diagrams add message ordering and failure paths.
