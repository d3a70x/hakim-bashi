"""Application log formatting and context-local request correlation."""

import json
import logging
from contextvars import ContextVar
from datetime import UTC, datetime

from app.core.config import Settings

request_id_context: ContextVar[str | None] = ContextVar("request_id", default=None)


class ApplicationFormatter(logging.Formatter):
    """Serialize only the fields used by application logs."""

    def __init__(self, *, json_output: bool) -> None:
        super().__init__()
        self.json_output = json_output

    def format(self, record: logging.LogRecord) -> str:
        fields: dict[str, object] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = request_id_context.get()
        if request_id is not None:
            fields["request_id"] = request_id
        for name in ("method", "path", "status", "duration_ms", "error_type", "frames"):
            if name in record.__dict__:
                fields[name] = record.__dict__[name]
        if self.json_output:
            return json.dumps(fields, ensure_ascii=True)
        message = f"{fields.pop('timestamp')} {fields.pop('level')} {fields.pop('message')}"
        context = " ".join(f"{key}={value}" for key, value in fields.items())
        return f"{message} {context}"


def configure_logging(settings: Settings) -> logging.Logger:
    """Create an app-owned logger without replacing process-wide logging handlers."""
    logger = logging.Logger("app", settings.log_level)
    handler = logging.StreamHandler()
    handler.setFormatter(ApplicationFormatter(json_output=settings.log_format == "json"))
    logger.addHandler(handler)
    return logger
