"""Centralized FastAPI exception handlers per specs/02-api.md."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions import DomainError


async def domain_exception_handler(_request: Request, exc: DomainError) -> JSONResponse:
    """Translate domain errors into standard `{"detail", "error_code"}` responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "error_code": exc.error_code,
        },
    )


async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Normalize FastAPI/Pydantic validation errors to the 422 API contract."""
    formatted_errors = [
        {
            "field": ".".join(str(part) for part in err.get("loc", ())),
            "message": err.get("msg", "Invalid value"),
            "type": err.get("type", "validation_error"),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed.",
            "error_code": "VALIDATION_ERROR",
            "errors": formatted_errors,
        },
    )


def register_exception_handlers(application: FastAPI) -> None:
    """Attach HTTP exception handlers to the FastAPI application."""
    application.add_exception_handler(
        DomainError,
        domain_exception_handler,  # type: ignore[arg-type]
    )
    application.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,  # type: ignore[arg-type]
    )
