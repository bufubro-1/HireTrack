FROM node:22.13.0-bookworm-slim AS node
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
COPY --from=node /usr/local/ /usr/local/
RUN npm install --global pnpm@11.28.5
WORKDIR /workspace/backend
COPY backend/requirements.lock ./requirements.lock
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock \
    && python -m pip install --no-cache-dir playwright==1.64.1 \
    && python -m pip check
ARG DEBIAN_SECURITY_SNAPSHOT=""
RUN if [ -n "$DEBIAN_SECURITY_SNAPSHOT" ]; then \
      sed -i "s|http://deb.debian.org/debian-security|https://snapshot.debian.org/archive/debian-security/${DEBIAN_SECURITY_SNAPSHOT}/|g" /etc/apt/sources.list.d/debian.sources; \
    fi \
    && python -m playwright install --with-deps chromium
WORKDIR /workspace/frontend
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
WORKDIR /workspace/backend
COPY backend/app ./app
COPY backend/tests ./tests
CMD ["python", "-m", "pytest", "tests/test_local_mongodb_integration.py", "-q", "-rs"]
