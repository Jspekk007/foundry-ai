FROM ghcr.io/astral-sh/uv:0.10.12 AS uv

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    APP_ENV=production \
    KNOWLEDGE_STORAGE_PATH=/var/lib/foundry/knowledge

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app
RUN mkdir -p /var/lib/foundry/knowledge && chown -R app:app /var/lib/foundry

COPY --from=uv /uv /uvx /bin/

COPY apps/api/pyproject.toml apps/api/uv.lock apps/api/README.md ./
RUN uv sync --locked --no-dev --extra knowledge --no-install-project
COPY apps/api/src ./src
COPY apps/api/alembic.ini ./alembic.ini
COPY apps/api/migrations ./migrations
RUN uv sync --locked --no-dev --extra knowledge

ENV PATH="/app/.venv/bin:$PATH"

USER app:app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health/ready', timeout=2)"]

CMD ["uvicorn", "foundry_ai.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log", "--timeout-graceful-shutdown", "30"]
