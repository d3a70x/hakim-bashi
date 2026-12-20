"""Start the default application using its configured bind address."""

import uvicorn

from app.main import app, settings


def main() -> None:
    """Run Uvicorn with the application settings and its own request logging."""
    uvicorn.run(
        app,
        host=settings.app_host,
        port=settings.app_port,
        access_log=False,
        timeout_graceful_shutdown=20,
    )


if __name__ == "__main__":
    main()
