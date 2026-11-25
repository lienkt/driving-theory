"""FastAPI application factory."""

from fastapi import FastAPI

from app.api.errors import register_error_handlers
from app.api.router import api_router

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Driving Theory API",
        version="0.1.0",
        summary="Read-only content API for the Belgian category B theory site.",
        openapi_url=f"{API_PREFIX}/openapi.json",
        docs_url=f"{API_PREFIX}/docs",
        redoc_url=None,
    )
    register_error_handlers(app)
    app.include_router(api_router, prefix=API_PREFIX)
    return app


app = create_app()
