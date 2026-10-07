# HireTrack frontend

Candidate portal foundation: published role list, title/skill search, location filter, role detail, and English/Turkish interface. English is the default. Job content is supplied by the employer and is not automatically translated.

## Local development

Use Node.js 20.19+ or 22.12+ and pnpm.

```sh
pnpm install
pnpm dev
pnpm test
pnpm lint
pnpm build
```

Copy `.env.example` to `.env.local` if configuration is needed. Default mode uses fictional jobs and visibly labels the preview. Set `VITE_USE_MOCKS=false` to use `GET /v1/jobs`; this backend endpoint is currently specified but not implemented. API errors do not silently fall back to demo data. No candidate data is collected. Login, applications, uploads, assessments, and staff screens are subsequent work.

The API client follows `../api/openapi.yaml`. No database credentials or server secrets belong in Vite environment variables. Language state is held in Zustand; it resets to English on reload. Hosting must rewrite client routes to `index.html`.
