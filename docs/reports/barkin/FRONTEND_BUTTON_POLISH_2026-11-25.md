# Frontend button polish — implementation and verification

Date: 25 November 2026 (Europe/Istanbul)
Owner: Barkin / frontend. Tracking: user-authorized task `frontend-button-polish`; no new GitHub Issue created.
Source: verified main `703836c23592b3b47b24383b3d9185ec26b0d818`.
Branch: `fix/frontend-button-polish`, isolated managed worktree.
Design reference: `docs/frontend/UI_SPEC_LITE.md` (existing restrained teal styling and responsive interface).

## Approved scope and plan

The user approved consistent button dimensions, icon/label alignment, form-action placement, a visual distinction for deactivation, short low-cost hover/pressed feedback and reduced-motion support. Preserve existing component APIs, event handlers, DOM order, disabled guards and hiring/authorization boundaries.

Approaches considered: CSS-only shared action styling with minimal existing JSX classes, versus a new animation package/component redesign. Use existing CSS and Button class forwarding to keep the change small and dependency-free. No continuous animation, JavaScript animation loop, geometry animation, shadow/blur animation or blanket will-change layer allocation.

Plan executed: isolate from current main; inspect and measure baseline; change shared styles and deactivation classes; run existing affected tests/lint/build; inspect desktop/mobile EN/TR behavior and keyboard focus; obtain read-only agent review. No commit, push or PR is authorized by the implementation request.

## What changed

- Shared primary/secondary buttons and action links use inline-flex, centered labels/icons, 8px gap, 44px minimum height, 104px minimum width and matching padding/line height.
- Form actions align at the end and wrap. At widths up to 480px direct action buttons/links occupy separate full-width rows. Heading actions also fill narrow screens.
- Account deactivation is separated from role saving and uses a restrained red outline; its existing confirmation uses a filled danger treatment. Text labels remain explicit; color is supplementary.
- Hover colors are restricted to fine pointers supporting hover. Optional 150ms transform feedback moves enabled controls only 1px; motion is entirely inside `prefers-reduced-motion:no-preference`.
- Existing focus outlines and disabled controls remain authoritative. No button action, label, request, persistence, API, backend, dependency or CI setting changed. This does not guarantee identical widths for every possible loading label.

Files: `frontend/src/styles.css`, `frontend/src/LiveUsers.tsx`, and this evidence note. Existing original-checkout edits and presentation outputs were preserved.

## Fresh checks

Existing dependencies were reused by an ignored node_modules junction; no installation. Windows Node 24.22.3, Vitest 3.2.7, Vite 6.4.4.

From `frontend/`:

```text
node node_modules/vitest/vitest.mjs run src/LiveUsers.test.tsx src/LiveApplication.test.tsx src/LiveInterviews.test.tsx src/JobManagement.test.tsx --maxWorkers=1 --no-file-parallelism --no-cache --configLoader runner
```

PASS: 48 tests in 4 files, 25.89s. Existing cases cover disabled/denied admin actions and confirmation, upload recovery, scorecard replay and job-form validation. These jsdom/mocked-HTTP tests do not render CSS. No new implementation-mirroring CSS unit tests were added for this reversible visual change.

- `node node_modules/eslint/bin/eslint.js .`: PASS.
- `node node_modules/typescript/bin/tsc -b`: PASS.
- `node node_modules/vite/bin/vite.js build`: PASS, 1677 modules; generated output ignored.
- `git diff --check`: PASS, existing line-ending conversion warnings only.

Actual in-app Chromium, localhost Vite demo mode (fictional data only):

- Baseline demo login button heights: primary 47px, secondary 43px. After change: both 45px, transform-only 0.15s transition.
- Recruiter demo navigation and create-job form opened normally.
- Keyboard Tab from Cancel to Save draft: visible solid 3px focus outline.
- Desktop 1280px, Turkish: both form actions 45px tall and same y-coordinate (452.59px), document width 1265px, no horizontal overflow.
- Mobile 375px, Turkish: both form actions 266px wide and 45px tall on separate rows, document width 360px. Screenshot visually inspected.
- Mobile 320px: both action widths 211px, document width 305px; no horizontal overflow. Viewport override reset after testing.
- Reduced-motion behavior verified statically via the media guard; OS-preference emulation was not available/run. No CPU/energy trace or target-device benchmark was run. A read-only browser animation-inventory call was unsupported, so no runtime idle-animation-count claim is made.
- Live administrator screen rendering and every route/breakpoint combination were NOT RUN in this visual browser check; existing admin regressions passed and the relevant CSS/JSX was reviewed.

A separate read-only agent review found no actionable defect in the diff, shared components, disabled/focus rules or responsive cascade. It did not run tests or a browser and does not replace human review.

## Handoff and limits

This is a local uncommitted implementation, not a published release. No secrets or real candidate data were accessed; no cloud, SES, AI or hiring operation occurred. No handler or server RBAC boundary changed. Device-specific performance and a real reduced-motion preference switch remain unmeasured. Human visual review is required before publication; commit/push/PR/merge require their applicable authorization. Review evidence belongs with this task and a future scoped PR if requested.

## Follow-up preview — menu, tables and cards

The user subsequently approved a small local visual pass on navigation, table feedback and card spacing. Only `styles.css` changed in this follow-up; prior button/LiveUsers changes were preserved.

- Navigation links have consistent icon alignment, a 44px minimum target and a teal active edge/background without changing route selection or DOM order.
- Summary cards use consistent padding, label line-height and label-to-value spacing; job-card titles wrap within their own column.
- Table rows receive static fine-pointer hover feedback and a separate keyboard focus-within tint. No animation, transition or timer was added by this pass. Horizontal table scrolling is retained.
- Shared panel headings no longer add redundant top margins when they are the first child.

Fresh verification on this final CSS: `node node_modules/typescript/bin/tsc -b` and `node node_modules/vite/bin/vite.js build` passed (1677 modules). `node node_modules/vitest/vitest.mjs run src/Staff.test.tsx src/JobManagement.test.tsx --maxWorkers=1 --no-file-parallelism --no-cache --configLoader runner` passed 16 tests across 2 files in 9.47s. `git diff --check` passed. The earlier 48-test/lint results above belong to the preceding button pass and were not repeated in full for this CSS-only follow-up.

Actual browser preview: recruitment overview opened in EN and TR; keyboard focus on a candidate link tinted its own table row `rgb(240,247,246)`. The narrow viewport requested at 375px reported an effective 341px in the read-only layout observation: document width 327px, equal metric-card heights (about 114px), and an internally scrolling table (728px content inside about 279px wrapper) without document overflow. Navigation retained `aria-current=page` and roughly 44px targets. Viewport override was reset. The user-facing preview remains open on the local recruitment overview; no real API/candidate data or hiring action was used.

This pass is an uncommitted preview on the same authorized task branch. No commit/push/PR/merge/deployment or application-behavior change was performed. Human visual feedback remains the next acceptance step.

## Authorized publication checkpoint

The user explicitly authorized final checks, a scoped commit/push and PR creation with one independent human reviewer. That supersedes the uncommitted/publication boundary recorded above; merge and deployment remain separately unauthorized.

Final-source checks on 25 November, from `frontend/`:

- `node node_modules/vitest/vitest.mjs run --maxWorkers=1 --no-file-parallelism --no-cache --configLoader runner`: **204 passed across 14 files**, exit 0, 58.30s.
- `node node_modules/eslint/bin/eslint.js .`: PASS.
- `node node_modules/typescript/bin/tsc -b`: PASS.
- `node node_modules/vite/bin/vite.js build`: PASS, 1677 modules, 3.49s.
- Final read-only agent review of both implementation files found no actionable findings, including the later navigation/card/table pass. It was static-only and does not replace human visual review.
- Scoped diff/whitespace inspection passed. Exactly the two implementation files and this evidence note are selected for publication. No synthetic test fixtures, local outputs, credentials or dependency changes are included.

Remote main was observed at `242b27ad3e6263cab76c1232af75fd9c95baab1b` before publication. The remote compare from this branch's base `703836c` shows no intervening change to `styles.css` or `LiveUsers.tsx`, but other frontend/auth/session work has landed. No fetch, merge or rebase was silently performed during publication. The local 204-test result is branch-source evidence, not combined-current-main acceptance; PR CI and human review remain required. Umut is the proposed sole domain reviewer for responsive UI, focus/disabled feedback and visual regressions.
