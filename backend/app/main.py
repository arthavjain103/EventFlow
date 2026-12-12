"""
EventFlow Backend - Main Application Entry Point

FastAPI application setup with health check endpoint.
"""
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError

from app.routers import auth_router
from app.routers.events import router as events_router
from app.routers.bookings import router as bookings_router

app = FastAPI(
    title="EventFlow API",
    description="Event ticket booking system",
    version="0.1.0"
)

# Allow the SPA (Vite dev/preview servers) to call the API cross-origin.
# Origins come from CORS_ORIGINS (comma-separated), matching .env.example.
_cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000"
    ).split(",")
    if origin.strip()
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
