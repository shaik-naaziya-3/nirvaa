from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.api.v1.ws import router as ws_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.services.ml_inference_service import ml_inference_service


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    ml_inference_service.get_model_info()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="NIRVAA — AI-Powered, Privacy-Preserving Personal Safety Platform for Women",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    app.include_router(ws_router)

    @app.get("/health", tags=["System"])
    def health() -> dict:
        info = ml_inference_service.get_model_info()
        return {
            "status": "ok",
            "app": settings.APP_NAME,
            "ml_model_available": info["available"],
            "ml_model_version": info["model_version"],
        }

    return app


app = create_app()
