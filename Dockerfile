ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.13.14
ARG PYTHON_IMAGE=python:3.12-slim-bookworm
FROM ${UV_IMAGE} AS uv
FROM ${PYTHON_IMAGE} AS dependencies

COPY --from=uv /uv /bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
WORKDIR /app
COPY pyproject.toml uv.lock ./

ARG INSTALL_DB=false
RUN --mount=type=cache,target=/root/.cache/uv \
    case "$INSTALL_DB" in \
        false) uv sync --locked --no-dev ;; \
        true) uv sync --locked --no-dev --extra db ;; \
        *) echo "INSTALL_DB must be true or false" >&2; exit 1 ;; \
    esac

FROM ${PYTHON_IMAGE} AS runtime
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production DOCS_ENABLED=false LOG_FORMAT=json

RUN groupadd --system app && useradd --system --gid app --no-create-home app
WORKDIR /app
COPY --from=dependencies /app/.venv .venv
COPY app ./app

USER app
EXPOSE 8000
CMD ["python", "-m", "app"]
