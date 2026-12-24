FROM ghcr.io/astral-sh/uv:0.13.16 AS uv
FROM python:3.15-slim

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --create-home app \
    && mkdir -p /opt/venv \
    && chown app:app /opt/venv

COPY --from=uv /uv /uvx /bin/

WORKDIR /app
COPY --chown=app:app pyproject.toml uv.lock README.md .python-version ./
COPY --chown=app:app alembic.ini ./
COPY --chown=app:app src ./src
COPY --chown=app:app migrations ./migrations

USER app
RUN uv sync --locked --no-dev

ENV PATH="/opt/venv/bin:$PATH"

CMD ["sh", "-c", "exec uvicorn backend.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
