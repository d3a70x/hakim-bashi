"""Pure ASGI middleware for request IDs and access logs."""

import logging
import re
from collections import defaultdict
from time import perf_counter
from uuid import uuid4

from fastapi.routing import APIRouter, iter_route_contexts
from starlette.datastructures import Headers, MutableHeaders
from starlette.routing import compile_path
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.logging import request_id_context

_REQUEST_ID = "X-Request-ID"
_VALID_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")


class RequestIDMiddleware:
    """Correlate concurrent requests and record status and elapsed time."""

    def __init__(self, app: ASGIApp, *, logger: logging.Logger, router: APIRouter) -> None:
        self.app = app
        self.logger = logger
        self.route_templates: dict[int, list[tuple[re.Pattern[str], str]]] = defaultdict(list)
        for route in iter_route_contexts(router.routes):
            if route.path is not None:
                pattern, template, _ = compile_path(route.path)
                self.route_templates[id(route.original_route)].append((pattern, template))

    def _path_template(self, scope: Scope) -> str:
        route = scope.get("route")
        templates = self.route_templates.get(id(route), ())
        if len(templates) == 1:
            return templates[0][1]
        path = scope["path"]
        root_path = scope.get("root_path", "").rstrip("/")
        if path.startswith(root_path + "/"):
            path = path[len(root_path) :]
        return next(
            (template for pattern, template in templates if pattern.fullmatch(path)),
            getattr(route, "path_format", "<unmatched>"),
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = Headers(scope=scope).getlist(_REQUEST_ID)
        request_id = (
            incoming[0] if len(incoming) == 1 and _VALID_ID.fullmatch(incoming[0]) else uuid4().hex
        )
        scope.setdefault("state", {})["request_id"] = request_id
        token = request_id_context.set(request_id)
        started = perf_counter()
        status = 500

        async def add_header(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)[_REQUEST_ID] = request_id
            await send(message)

        try:
            await self.app(scope, receive, add_header)
        finally:
            try:
                self.logger.info(
                    "HTTP request",
                    extra={
                        "method": scope["method"],
                        "path": self._path_template(scope),
                        "status": status,
                        "duration_ms": round((perf_counter() - started) * 1000, 2),
                    },
                )
            finally:
                request_id_context.reset(token)
