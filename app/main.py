# -*- coding: utf-8 -*-

# ======================================================================
# app/main.py
# Entry point. Dos formas de arrancar:
# - `python -m app.main`: host y puerto desde .env (UVICORN_HOST / UVICORN_PORT),
#   recarga automática solo en development.
# - `uv run --env-file .env uvicorn app.main:app --reload`: uvicorn lee las
#   mismas UVICORN_* del entorno (sin --env-file no las ve: arranca en 8000).
# ======================================================================

from app.app_factory import create_app

app = create_app()


if __name__ == "__main__":
    import uvicorn

    from app.common.config import settings

    uvicorn.run(
        "app.main:app",
        host=settings.UVICORN_HOST,
        port=settings.UVICORN_PORT,
        reload=settings.APP_ENV == "development",
    )
