import math
import threading
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api.v1.health import get_health
from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.database.mongodb import TRANSIENT_MONGO_ERRORS, MongoDBManager
from app.schemas.health import HealthResponse

logger = get_logger("kharizent.main")


def _sanitize_json_value(value: Any) -> Any:
    """Convert non-finite floats (NaN/Infinity) so validation error responses stay JSON-compliant."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, Exception):
        return str(value)
    if isinstance(value, dict):
        return {k: _sanitize_json_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_sanitize_json_value(v) for v in value]
    if isinstance(value, tuple):
        return [_sanitize_json_value(v) for v in value]
    return value


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage startup index verification and graceful database shutdown."""
    settings = get_settings()
    logger.info(
        "Starting %s (%s) in %s mode",
        settings.app_name,
        settings.app_version,
        settings.app_env,
    )
    if settings.resolved_mongodb_uri:
        def _init_indexes() -> None:
            try:
                MongoDBManager.ensure_indexes(settings)
            except PyMongoError as exc:
                logger.warning("Deferred MongoDB index initialization: %s", exc.__class__.__name__)

        threading.Thread(target=_init_indexes, daemon=True).start()
    yield
    MongoDBManager.close_client()
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Construct and configure the KHARIZENT AI FastAPI application."""
    settings: Settings = get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        description=(
            "KHARIZENT AI — An Explainable Human Potential Intelligence and "
            "Adaptive Career Evolution System. Central innovation: Personal Career Digital Twin."
        ),
        version=settings.app_version,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.parsed_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(RequestValidationError)
    async def request_validation_exception_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"detail": jsonable_encoder(_sanitize_json_value(exc.errors()))},
        )

    @app.exception_handler(PyMongoError)
    async def mongodb_exception_handler(_: Request, exc: PyMongoError) -> JSONResponse:
        if isinstance(exc, TRANSIENT_MONGO_ERRORS):
            MongoDBManager.reset_client()
            logger.warning("Transient MongoDB request failure (%s)", exc.__class__.__name__)
            return JSONResponse(
                status_code=503,
                content={
                    "error": "database_unavailable",
                    "retryable": True,
                    "detail": (
                        "Database connection is temporarily unavailable. Your form inputs have not "
                        "been discarded—check your internet connection or MongoDB Atlas IP access list "
                        "and retry."
                    ),
                },
            )
        logger.error("Non-transient MongoDB operation failure (%s)", exc.__class__.__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": "database_operation_error",
                "retryable": False,
                "detail": "A database schema or operation error occurred. Please check server logs.",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server exception: %s", exc.__class__.__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "message": "An unexpected internal error occurred.",
            },
        )

    @app.get("/", tags=["Root"], summary="API root metadata")
    def read_root() -> dict[str, str]:
        return {
            "product": settings.app_name,
            "tagline": settings.app_tagline,
            "core_concept": "Personal Career Digital Twin",
            "docs_url": "/docs",
            "health_url": f"{settings.api_v1_prefix}/health",
        }

    @app.get("/health", response_model=HealthResponse, tags=["Health"], summary="Root health alias")
    def read_root_health() -> HealthResponse:
        return get_health(settings=settings)

    app.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
