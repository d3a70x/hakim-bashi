"""ASGI entry point for the stateless reference application."""

from app.factory import create_app
from examples.stateless_module.router import router

app = create_app(api_routers=(router,))
