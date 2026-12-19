"""Structured logging: JSON lines to logs/tripmate.jsonl, readable lines to console."""
import json
import logging
from datetime import datetime, timezone

from app.config import get_settings

_RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__.keys()) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        # Anything passed via extra={...} becomes a structured field.
        for key, value in record.__dict__.items():
            if key not in _RESERVED:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def setup_logging() -> None:
    settings = get_settings()
    settings.logs_dir.mkdir(exist_ok=True)

    root = logging.getLogger()
    if getattr(root, "_tripmate_configured", False):
        return
    root.setLevel(settings.log_level)

    file_handler = logging.FileHandler(settings.logs_dir / "tripmate.jsonl", encoding="utf-8")
    file_handler.setFormatter(JsonFormatter())
    root.addHandler(file_handler)

    console = logging.StreamHandler()
    console.setLevel(logging.WARNING)  # keep terminal clean; traces are printed by the app itself
    console.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
    root.addHandler(console)

    root._tripmate_configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)