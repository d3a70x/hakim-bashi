"""Serve the clinic UI alongside the API."""

from html import escape
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import Settings

_UI = Path(__file__).parent
_FONT = _UI.parent / "modules" / "documents" / "fonts" / "IBMPlexSansArabic-Regular.ttf"


def mount_clinic_ui(app: FastAPI, settings: Settings) -> None:
    async def clinic_font() -> FileResponse:
        return FileResponse(_FONT, media_type="font/ttf")

    app.add_api_route(
        "/clinic-assets/IBMPlexSansArabic-Regular.ttf",
        clinic_font,
        methods=["GET"],
        include_in_schema=False,
    )
    app.mount("/clinic-assets", StaticFiles(directory=_UI / "assets"), name="clinic-assets")
    html = (
        (_UI / "index.html")
        .read_text(encoding="utf-8")
        .replace("{{API_PREFIX}}", escape(settings.api_prefix, quote=True))
        .replace("{{CLINIC_TIMEZONE}}", escape(settings.clinic_timezone, quote=True))
    )

    async def clinic_ui() -> HTMLResponse:
        return HTMLResponse(
            html,
            headers={
                "Cache-Control": "no-store",
                "Content-Security-Policy": (
                    "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
                    "object-src 'none'; form-action 'self'; img-src 'self' data:"
                ),
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
            },
        )

    for path in ("/", "/login", "/register", "/admin/login"):
        app.add_api_route(path, clinic_ui, methods=["GET"], include_in_schema=False)
