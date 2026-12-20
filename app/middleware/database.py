"""Bind the opt-in ORM registry to the request task."""

import asyncio

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.lifespan import Runtime


class DatabaseContextMiddleware:
    """Run model-backed requests in their application's Tortoise context."""

    def __init__(self, app: ASGIApp, *, runtime: Runtime) -> None:
        self.app = app
        self.runtime = runtime

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        database = self.runtime.database
        if scope["type"] not in {"http", "websocket"} or database is None:
            await self.app(scope, receive, send)
            return
        context = database.request_context()
        if context is None:
            await self.app(scope, receive, send)
            return

        async def handle_request() -> None:
            await self.app(scope, receive, send)

        await asyncio.create_task(handle_request(), context=context)
