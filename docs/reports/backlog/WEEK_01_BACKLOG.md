# HireTrack — MVP Delivery: Week 1 Backlog

This file is the canonical and importable backlog source until GitHub Project
access is established. Once the Project is created, the issue fields, text, and
dependencies below will be migrated as-is. GitHub CLI installation, login, and
`project` scope authorization are outside the scope of this document change;
until access is provided, the blocker is recorded as `BLK-01`.

## Project Configuration

- **Name:** `HireTrack — MVP Delivery`
- **Fields:** `Status` (`Backlog`, `Ready`, `In Progress`, `In Review`,
  `Blocked`, `Done`), `Owner`, `Week`, `Work Package`, `Priority`,
  `Evidence/PR`, `Blocker`.
- **Views:** Kanban by Status; table filtered by `Week = 1`; view showing only
  critical-path packages (`A`, `B`, `C`, `D`, `F`, `H`, `I`).
- **Initial blocker:** `BLK-01 — Awaiting GitHub Project admin access / CLI
  project scope verification.` Owner: Emirhan (handed over from Efe on October 11). Evidence: project URL and
  Project settings screenshot. Status: `Blocked` only for the Project setup task.

## Epics (PERT A–H)

| Epic | Work Package | Owner | Dependency | Priority | Week |
|---|---|---|---|---|---|
| A | Requirement definition, backlog, and acceptance criteria | Efe / Oğuzhan / Umut | — | P0 | 1 |
| B | Data model, RBAC, workflow, and BDD analysis | Efe / Oğuzhan / Umut | A | P0 | 2 |
| C | Architecture design and development/CI foundation | Efe / Barkın / Kaan / Emirhan | B | P0 | 3 |
| D | Core ATS: auth, RBAC, requisition, and application | Efe / Barkın / Umut | C | P0 | 4–5 |
| E | PDF, AI assessment, embedding, and audit | Kaan / Efe / Umut | C; D application contract | P0 | 5–6 |
| F | Workflow, pipeline, scorecard, and notification | Oğuzhan / Efe / Barkın | D | P0 | 6–7 |
| G | Integration, BDD, security, and performance | Umut / Emirhan / team | E; +5 business days after F start | P0 | 7 |
| H | Stabilization, demo deployment, and code freeze | Oğuzhan / Efe / team | F, G | P0 | 8 |

> PERT closure activity `I` is tracked separately as a milestone; it is not an
> epic. See the [PERT network](../../CMPE331/pert_chart.plantuml) for the critical
> path and the [Gantt chart](../../CMPE331/gantt_chart.plantuml) for dates.

## Week 1 Sub-Issues

| ID / Title | Epic | Owner | Dependency | Acceptance Criterion | Evidence Field | Initial Status |
|---|---|---|---|---|---|---|
| W1-01 — Baseline requirement and scope confirmation | A | Efe | — | `REQUIREMENTS.md` v1.0 is accepted as baseline; no out-of-Charter scope is added; human decision rule is visible. | Baseline link, review note/PR | Done |
| W1-02 — Project backlog configuration | A | Emirhan (handed over from Efe) | W1-01 | Project name, seven fields, and three views are defined; epics A–H and sub-issues are linked. | Project URL, screenshot, or this file; `BLK-01` | Blocked |
| W1-03 — Data entities and minimization analysis | B | Efe / Kaan | W1-01 | Nine core entities, relationships, GCS/Mongo separation, non-retained data, and audit principles are documented. | `ANALYSIS.md` sections 1–3, PR | Done |
| W1-04 — RBAC and pipeline human control | B | Efe / Oğuzhan | W1-01 | Five-role permission matrix, assignment constraints, and authorized human rule for Offer/Rejected are documented. | `ANALYSIS.md` sections 4–5, PR | Done |
| W1-05 — OpenAPI contract draft | C | Efe | W1-03, W1-04 | OpenAPI 3.x document includes JWT, 401/403/422, schemas, and specified endpoints; no AI decision endpoint exists. | `api/openapi.yaml`, validator output/PR | Done |
| W1-06 — Traceability and risk register | A / B | Efe / Umut / Emirhan | W1-01 | Every FR/NFR has an analysis or contract reference; open parameters have an owner, decision date, and mitigation record. | `ANALYSIS.md` sections 6–7, PR | Done |
| W1-07 — Week 1 quality check | A | Umut | W1-03–W1-06 | Markdown links, Mermaid, and OpenAPI are validated; issue rows contain owner/acceptance/evidence fields. | Validation command output/PR | Ready |

## Import and Operating Note

Each row is imported into a GitHub issue; the `Work Package` field is populated
with the epic letter, the `Week` field with the target week, and the
`Evidence/PR` field with the evidence above. On Mondays, eligible tasks are
moved to `Ready` and active tasks to `In Progress`. Every Sunday, acceptance
evidence and `Blocker` status are reviewed. When `BLK-01` is resolved, W1-02
moves to `Ready` and this file is synchronized with the Project.
