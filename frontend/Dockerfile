# Static web image for the EC2 release (#102). The build stage runs on the
# build platform because its output is platform-independent; the runtime stage
# only copies files, so an Arm64 image needs no emulation for this Dockerfile.
# Requires BuildKit (default `docker build`/buildx), which defines BUILDPLATFORM.
FROM --platform=$BUILDPLATFORM node:22.13.0-bookworm-slim AS build
WORKDIR /app

# Same pnpm version as CI (.github/workflows/ci.yml).
RUN npm install --global pnpm@11.28.5
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY index.html tsconfig.json vite.config.ts ./
COPY public ./public
COPY src ./src
# Same-origin API behind nginx; the release never uses mock data.
ENV VITE_API_BASE_URL=/v1 \
    VITE_USE_MOCKS=false
RUN pnpm run build

FROM nginx:stable-alpine
COPY nginx.staging.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
