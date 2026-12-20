"""Start the default application using its configured bind address."""

import uvicorn

from app.core.config import Settings
from app.factory import create_app


def main() -> None:
    """Run Uvicorn with the application settings and its own request logging."""
    settings = Settings()
    uvicorn.run(
        create_app(settings),
        host=settings.app_host,
        port=settings.app_port,
        access_log=False,
        timeout_graceful_shutdown=20,
    )


if __name__ == "__main__":
    main()
