"""RFC 9457 error responses with safe, stable details."""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from foundry_ai.core.logging import request_id_context
from foundry_ai.features.generation.errors import GenerationError

PROBLEM_BASE = "urn:foundry-ai:problem:"
logger = logging.getLogger("foundry.errors")


def problem_response(
    *,
    status: int,
    problem_type: str,
    title: str,
    detail: str,
    headers: dict[str, str] | None = None,
    **extensions: Any,
) -> JSONResponse:
    """Create an RFC 9457 response without leaking internal details."""

    return JSONResponse(
        status_code=status,
        content={
            "type": f"{PROBLEM_BASE}{problem_type}",
            "title": title,
            "status": status,
            "detail": detail,
            **extensions,
        },
        headers=headers,
        media_type="application/problem+json",
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Install one safe translation boundary for all application failures."""

    @app.exception_handler(GenerationError)
    async def handle_generation_error(
        request: Request, exc: GenerationError
    ) -> JSONResponse:
        logger.warning(
            "Generation request failed",
            extra={
                "request_id": request_id_context.get(),
                "failure_code": exc.problem_type,
            },
        )
        return problem_response(
            status=exc.status_code,
            problem_type=exc.problem_type,
            title=exc.title,
            detail=exc.detail,
            headers=exc.headers,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        try:
            title = HTTPStatus(exc.status_code).phrase
        except ValueError:
            title = "HTTP error"

        approval_detail: object = exc.detail
        if (
            exc.status_code == 409
            and isinstance(approval_detail, dict)
            and approval_detail.get("code") == "external_approval_required"
        ):
            approval_message = approval_detail.get("message")
            if not isinstance(approval_message, str):
                approval_message = None
        else:
            approval_message = None

        if approval_message is not None:
            return problem_response(
                status=exc.status_code,
                problem_type="external-approval-required",
                title=title,
                detail=approval_message,
                code="external_approval_required",
            )

        return problem_response(
            status=exc.status_code,
            problem_type="http-error",
            title=title,
            detail=(
                "The requested resource was not found."
                if exc.status_code == 404
                else "The request could not be processed."
            ),
            headers={
                key: value
                for key, value in (exc.headers or {}).items()
                if key.lower() in {"retry-after", "www-authenticate"}
            },
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = [
            {"location": [str(part) for part in error["loc"]], "code": error["type"]}
            for error in exc.errors()[:20]
        ]
        return problem_response(
            status=422,
            problem_type="validation-error",
            title="Request validation failed",
            detail="One or more request fields are invalid.",
            errors=errors,
            errors_truncated=len(exc.errors()) > len(errors),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "Unhandled request error",
            extra={
                "request_id": request_id_context.get(),
                "exception_type": type(exc).__name__,
            },
        )
        return problem_response(
            status=500,
            problem_type="internal-error",
            title="Internal Server Error",
            detail="An unexpected error occurred.",
        )
