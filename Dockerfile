# syntax=docker/dockerfile:1.7
# ======================================================================
# Dockerfile — API (FastAPI + scheduler)
#
# Build:  docker build -t trading-api .
# Run:    docker run --env-file .env -p 8000:8000 trading-api
#
# - Al arrancar aplica las migraciones (alembic upgrade head) y levanta
#   uvicorn. RUN_MIGRATIONS=false para saltarlas.
# - Toda la config llega por variables de entorno (Coolify → Environment
#   Variables). El .env NO entra en la imagen (.dockerignore).
# - El scheduler corre dentro de la API: el lock de líder en MySQL evita
#   que dos contenedores (deploy sin caída) o varios workers lo dupliquen.
# ======================================================================

# ----------------------------------------------------------------------
# 1) Dependencias: uv instala el .venv desde uv.lock (sin dev)
# ----------------------------------------------------------------------
FROM python:3.12-slim-trixie AS builder

COPY --from=ghcr.io/astral-sh/uv:0.12 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --frozen --no-dev

# ----------------------------------------------------------------------
# 2) Runtime: solo Python + .venv + código, usuario sin privilegios
# ----------------------------------------------------------------------
FROM python:3.12-slim-trixie

# curl: lo usa el health check (Coolify lo exige dentro del contenedor)
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system app \
    && useradd --system --gid app --no-create-home app

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY alembic.ini ./
COPY database ./database
COPY app ./app
COPY --chmod=0755 docker/api-entrypoint.sh /usr/local/bin/api-entrypoint

# uvicorn lee sus opciones de las variables UVICORN_* (mismo nombre que en
# el .env de desarrollo). FORWARDED_ALLOW_IPS: solo se confía en el
# X-Forwarded-For que añade el proxy de la red interna de Docker (Traefik
# en Coolify); uvicorn toma la IP real desde la derecha, así que un
# cliente no puede falsearla. Con "*" sí podría. La app usa esa IP
# (client_ip() en rate_limiter.py) y no vuelve a leer la cabecera.
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    NUMBA_CACHE_DIR=/tmp/numba-cache \
    UVICORN_HOST=0.0.0.0 \
    UVICORN_PORT=8000 \
    UVICORN_PROXY_HEADERS=true \
    FORWARDED_ALLOW_IPS="10.0.0.0/8,172.16.0.0/12,192.168.0.0/16" \
    UVICORN_TIMEOUT_GRACEFUL_SHUTDOWN=20 \
    RUN_MIGRATIONS=true

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${UVICORN_PORT}/health" > /dev/null || exit 1

ENTRYPOINT ["api-entrypoint"]
CMD ["uvicorn", "app.main:app"]
