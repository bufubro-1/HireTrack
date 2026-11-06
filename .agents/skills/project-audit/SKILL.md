---
name: project-audit
description: Perform a read-only HireTrack remediation audit against AUDIT.md and report evidence for F01–F11.
---

Read AUDIT.md and its remediation tracker before inspecting evidence. Follow the stricter audit boundaries: do not modify files, Git state, GitHub resources or checkboxes; do not run mutating tests, install dependencies or start services. Examine F01–F11 and relevant regressions against their acceptance criteria. Distinguish static, historical, live and unavailable evidence. Report each finding with status RESOLVED, PARTIAL, OPEN, UNVERIFIED or REGRESSION, evidence, related task and next owner action. Print the structured Markdown report in chat; never save it without separate authorization. Missing access is UNVERIFIED, not proof of enforcement.
