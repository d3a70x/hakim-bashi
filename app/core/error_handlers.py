"""Problem Details responses and an ASGI boundary for unexpected failures."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from pathlib import PurePath
from traceback import walk_tb
from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp, HTTPExceptionHandler, Message, Receive, Scope, Send

from app.core.exceptions import (
    ApplicationError,
    AuthenticationError,
    AuthorizationError,
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    RateLimitError,
    SmsDeliveryError,
)

PROBLEM_MEDIA_TYPE = "application/problem+json"

_APPLICATION_STATUS: dict[type[ApplicationError], int] = {
    NotFoundError: 404,
    ConflictError: 409,
    BusinessRuleError: 422,
    AuthenticationError: 401,
    AuthorizationError: 403,
    RateLimitError: 429,
    SmsDeliveryError: 503,
}


class ProblemDetails(BaseModel):
    """Public payload for HTTP failures."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str
    code: str
    request_id: str | None = None
    errors: list[dict[str, str | list[str | int]]] | None = None


def problem_documentation(*statuses: int) -> dict[int | str, dict[str, object]]:
    """Describe the Problem Details media type and schema in OpenAPI."""
    return {
        status: {
            "description": HTTPStatus(status).phrase,
            "content": {PROBLEM_MEDIA_TYPE: {"schema": ProblemDetails.model_json_schema()}},
        }
        for status in statuses
    }


def _problem(
    request: Request,
    status: int,
    code: str,
    detail: str,
    *,
    headers: Mapping[str, str] | None = None,
    errors: list[dict[str, str | list[str | int]]] | None = None,
) -> Response:
    safe_headers = {
        name: value
        for name, value in (headers or {}).items()
        if name.lower() not in {"content-length", "content-type"}
    }
    if status < 200 or status in {204, 205, 304}:
        return Response(status_code=status, headers=safe_headers)
    try:
        title = HTTPStatus(status).phrase
    except ValueError:
        title = "HTTP Error"
    content = ProblemDetails(
        title=title,
        status=status,
        detail=detail,
        instance=request.url.path,
        code=code,
        request_id=getattr(request.state, "request_id", None),
        errors=errors,
    )
    return JSONResponse(
        content.model_dump(exclude_none=True),
        status_code=status,
        headers=safe_headers,
        media_type=PROBLEM_MEDIA_TYPE,
    )


async def _application_error(request: Request, exc: ApplicationError) -> Response:
    status = next(
        (status for error, status in _APPLICATION_STATUS.items() if isinstance(exc, error)), 400
    )
    return _problem(request, status, exc.code, exc.detail)


async def _http_error(request: Request, exc: HTTPException) -> Response:
    detail = exc.detail if isinstance(exc.detail, str) else "The request could not be completed."
    if exc.status_code >= 500:
        detail = "The service is temporarily unable to complete the request."
    return _problem(
        request, exc.status_code, f"HTTP_{exc.status_code}", detail, headers=exc.headers
    )


async def _validation_error(request: Request, exc: RequestValidationError) -> Response:
    errors: list[dict[str, str | list[str | int]]] = []
    for error in exc.errors():
        location = list(error["loc"])
        if error["type"] == "extra_forbidden":
            location = location[:1]
        errors.append({"location": location, "code": error["type"]})
    return _problem(request, 422, "VALIDATION_ERROR", "Request validation failed.", errors=errors)


def register_exception_handlers(app: FastAPI) -> None:
    """Register handlers for expected request and application failures."""
    # Starlette dispatches with the exception class supplied for each handler.
    app.add_exception_handler(ApplicationError, cast(HTTPExceptionHandler, _application_error))
    app.add_exception_handler(HTTPException, cast(HTTPExceptionHandler, _http_error))
    app.add_exception_handler(RequestValidationError, cast(HTTPExceptionHandler, _validation_error))


class UnexpectedErrorMiddleware:
    """Handle unanticipated HTTP failures without logging exception messages or inputs."""

    def __init__(self, app: ASGIApp, *, logger: logging.Logger) -> None:
        self.app = app
        self.logger = logger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        started = False

        async def track_start(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, track_start)
        except Exception as exc:
            frames = [
                f"{PurePath(frame.f_code.co_filename).name}:{line}:{frame.f_code.co_name}"
                for frame, line in walk_tb(exc.__traceback__)
            ]
            self.logger.error(
                "Unhandled application error",
                extra={"error_type": type(exc).__name__, "frames": frames},
            )
            if started:
                # The server must terminate an incomplete response. Keep its log safe as well.
                raise RuntimeError("HTTP response failed after headers were sent") from None
            response = _problem(
                Request(scope), 500, "INTERNAL_SERVER_ERROR", "An unexpected error occurred."
            )
            await response(scope, receive, send)
