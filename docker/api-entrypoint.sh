#!/bin/sh
# ======================================================================
# docker/api-entrypoint.sh
# Aplica las migraciones pendientes y luego arranca el comando del
# contenedor (uvicorn por defecto). Si la migración falla, la API no
# arranca: Coolify mantiene el contenedor anterior en pie.
# ======================================================================
set -eu

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
    echo "[entrypoint] alembic upgrade head"
    alembic upgrade head
fi

exec "$@"
