# HireTrack frontend

Candidate portal foundation: published role list, title/skill search, location filter, role detail, demo application form/review, and English/Turkish interface. English is the default. Job content is supplied by the employer and is not automatically translated.

## Local development

Use Node.js 20.19+ or 22.12+ and pnpm.

```sh
pnpm install
pnpm dev
pnpm test
pnpm lint
pnpm build
```

Copy `.env.example` to `.env.local` if configuration is needed. Default mode uses fictional jobs and visibly labels the preview. Set `VITE_USE_MOCKS=false` to use `GET /v1/jobs`; this backend endpoint is currently specified but not implemented. API errors do not silently fall back to demo data. Login, live applications/uploads, assessments, and staff screens are subsequent work.

## Demo application

From a role detail, select **Preview application**, enter fictional contact details, and select a sample PDF. Review the details, edit them, or finish the demo. Contact details and file selection exist only in component memory; nothing is transmitted or persisted. Completing the demo clears them. Navigating away discards the draft.

Contact fields follow the CandidateContact schema (full name, email, optional phone). File selection checks extension, MIME when available, nonzero size, and filename length. These are client-side usability checks, not secure PDF validation; authoritative validation belongs on the backend. No maximum file size is invented while R-01 is pending. The UI does not read or parse the PDF. Application creation, signed upload, upload finalization, candidate authorization, and the real size limit must be agreed with backend/AI/DevOps before enabling live submission. In live API mode the demo form is unavailable, preventing real roles from appearing to accept applications.

The API client follows `../api/openapi.yaml`. No database credentials or server secrets belong in Vite environment variables. Language state is held in Zustand; it resets to English on reload. Hosting must rewrite client routes to `index.html`.
