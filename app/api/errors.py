"""Error handlers and HTTP exception utilities."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.schemas.common import ErrorDetail, ErrorResponse


async def validation_exception_handler(
    request: Request,  # noqa: ARG001
    exc: RequestValidationError | ValidationError,
) -> JSONResponse:
    """Handle Pydantic validation errors and return HTTP 400."""
    errors = exc.errors() if hasattr(exc, "errors") else []

    # Format validation errors into details
    details: dict[str, list[str]] = {}
    for error in errors:
        loc = ".".join(str(part) for part in error.get("loc", []))
        msg = error.get("msg", "Invalid value")
        if loc not in details:
            details[loc] = []
        details[loc].append(msg)

    error_response = ErrorResponse(
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            message="Invalid request parameters",
            details=details if details else None,
        )
    )

    return JSONResponse(
        status_code=400,
        content=error_response.model_dump(mode="json"),
    )


async def generic_exception_handler(
    request: Request,  # noqa: ARG001
    exc: Exception,  # noqa: ARG001
) -> JSONResponse:
    """Handle unexpected exceptions and return HTTP 500."""
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            details=None,
        )
    )

    return JSONResponse(
        status_code=500,
        content=error_response.model_dump(mode="json"),
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers on the FastAPI app."""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)  # type: ignore[arg-type]
    # Note: Generic exception handler is commented out to allow FastAPI's default
    # error handling in development. Uncomment for production.
    # app.add_exception_handler(Exception, generic_exception_handler)
