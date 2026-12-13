"""
EventFlow Backend - Main Application Entry Point

FastAPI application setup with health check endpoint.
"""
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.database import engine
from app.models import Base
from app.routers import auth_router
from app.routers.bookings import router as bookings_router
from app.routers.events import router as events_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Create tables if the database is fresh. Production startup runs no
    # migrations (Dockerfile CMD is plain uvicorn, and alembic/001 assumes
    # an existing events table), so a new Render Postgres would otherwise
    # 500 on every DB-backed endpoint. create_all only creates missing
    # tables, so this is a no-op for already-migrated databases. A
    # database-connection failure is logged loudly (visible in Render
    # logs) instead of crashing startup, so /health keeps reporting.
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    except Exception:  # logged below; startup must continue
        logger.exception(
            "Database initialisation failed — check DATABASE_URL in the "
            "host environment (Render dashboard → service → Environment)"
        )
    yield


app = FastAPI(
    title="EventFlow API",
    description="Event ticket booking system",
    version="0.1.0",
    lifespan=lifespan,
)


# Registered before CORSMiddleware so it sits *inside* CORS: unhandled
# errors become the standard JSON envelope while CORS can still attach
# Access-Control-Allow-Origin (Starlette's plain-text 500s bypass CORS,
# which browsers report as a misleading network/CORS failure).
@app.middleware("http")
async def json_error_middleware(request, call_next):
    try:
        return await call_next(request)
    except Exception:  # converted to the JSON 500 envelope below
        logger.exception(
            "Unhandled error on %s %s", request.method, request.url.path
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Something went wrong on our side. Please try again in a moment.",
                }
            },
        )

# Allow the SPA (Vite dev/preview servers) to call the API cross-origin.
# Origins come from settings.CORS_ORIGINS (comma-separated, loaded from
# the environment / .env by Settings), matching .env.example.
_cors_origins = [
    origin.strip() for origin in settings.CORS_ORIGINS.split(",") if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc: HTTPException):
    """
    Custom handler for HTTP exceptions.
    Returns the detail as-is if it's already formatted.
    """
    # If detail is a dict with "error" key, return it directly
    if isinstance(exc.detail, dict):
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.detail
        )
    
    # Otherwise, wrap it in standard error format
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": "ERROR",
                "message": exc.detail
            }
        }
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc: RequestValidationError):
    """
    Custom handler for validation errors.
    Returns consistent error format with 422 status.
    """
    errors = exc.errors()
    error_messages = []
    
    for error in errors:
        field = " -> ".join(str(loc) for loc in error["loc"])
        message = error["msg"]
        error_messages.append(f"{field}: {message}")
    
    # Serialize errors properly (convert non-serializable objects)
    serialized_errors = []
    for error in errors:
        serialized_error = {
            "type": error["type"],
            "loc": error["loc"],
            "msg": error["msg"],
            "input": str(error.get("input", "")),
        }
        if "url" in error:
            serialized_error["url"] = error["url"]
        serialized_errors.append(serialized_error)
    
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "; ".join(error_messages),
                "details": serialized_errors
            }
        }
    )


# Include routers
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings_router)


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and deployment verification."""
    return {"status": "ok"}
