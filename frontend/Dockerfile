FROM --platform=$BUILDPLATFORM node:22-bookworm-slim AS build
WORKDIR /app

RUN npm install --global pnpm@11.28.5
COPY package.json pnpm-lock.yaml pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

COPY index.html tsconfig.json vite.config.ts ./
COPY public ./public
COPY src ./src
ENV VITE_API_BASE_URL=/v1 \
    VITE_USE_MOCKS=false
RUN pnpm run build

FROM nginx:stable-alpine
COPY nginx.staging.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 8080
