"""FastAPI application entry point (Phase 2).

Provides GET /api/health and POST /api/analyze compatible with the existing
vanilla HTML/CSS/JS frontend. Database persistence, skill extraction, job
parsing, and matching remain deferred to later phases.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.candidates import router as candidates_router
from .api.extract import router as extract_router
from .api.jobs import router as jobs_router
from .api.matching import router as matching_router
from .api.resume import router as resume_router
from .config import settings

app = FastAPI(
    title="Intelligent Talent Screening Platform API",
    version="0.1.0",
    debug=settings.debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Accept"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request,
    _exc: RequestValidationError,
) -> JSONResponse:
    """Return a clean, stable error contract for invalid request bodies."""
    return JSONResponse(
        status_code=400,
        content={
            "error": "Invalid request body. Expected JSON with a string 'resumeText' field.",
            "code": "INVALID_INPUT",
        },
    )


@app.exception_handler(Exception)
async def internal_exception_handler(
    _request: Request,
    _exc: Exception,
) -> JSONResponse:
    """Prevent leaking stack traces or internal details on unexpected errors."""
    return JSONResponse(
        status_code=500,
        content={
            "error": "An unexpected internal error occurred.",
            "code": "INTERNAL_ERROR",
        },
    )


@app.get(f"{settings.api_prefix}/health", tags=["system"])
def health_check() -> dict[str, str]:
    """Basic liveness endpoint confirming the backend service is running."""
    return {
        "status": "ok",
        "service": "talent-screening-backend",
    }


app.include_router(resume_router, prefix=settings.api_prefix)
app.include_router(candidates_router, prefix=settings.api_prefix)
app.include_router(jobs_router, prefix=settings.api_prefix)
app.include_router(matching_router, prefix=settings.api_prefix)
app.include_router(extract_router, prefix=settings.api_prefix)
