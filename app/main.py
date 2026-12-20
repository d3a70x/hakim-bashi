"""Default ASGI application with operational routes only."""

from app.factory import create_app

app = create_app()
