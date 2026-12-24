# One image, three entrypoints: api, worker, migrate. Non-root; runs on a read-only root filesystem.
FROM node:20-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
COPY openapi/ /openapi/
RUN npm run check

FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11.15 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/app/.venv
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ src/
RUN uv sync --frozen --no-dev --no-editable

FROM python:3.12-slim
RUN useradd --uid 10001 --user-group --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY normpacks/ /app/normpacks/
COPY models/ /app/models/
COPY eval/demo/sample.yaml eval/demo/expected.yaml /app/eval/demo/
COPY eval/demo/documents/text/ /app/eval/demo/documents/text/
COPY eval/demo/documents/files/ /app/eval/demo/documents/files/
COPY --from=web /web/dist/ /app/web/dist/
COPY site/ /app/site/
COPY LICENSE /app/LICENSE
ENV PATH=/app/.venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    THEAUDITFLOW_IMAGE=1 \
    NORMPACK_DIR=/app/normpacks \
    LLM_MODELS_FILE=/app/models/profiles.yaml \
    SAMPLE_DIR=/app/eval/demo \
    WEB_DIR=/app/web/dist \
    SITE_DIR=/app/site \
    HOME=/tmp
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["theauditflow"]
CMD ["api"]
