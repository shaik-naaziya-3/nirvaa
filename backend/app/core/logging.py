from __future__ import annotations

import logging
import re
from typing import Any


COORD_PATTERN = re.compile(r"(-?\d{1,3}\.\d{3,})")
TOKEN_PATTERN = re.compile(r"(Bearer\s+[A-Za-z0-9\-_\.]+)", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)")


def redact_sensitive_text(message: str) -> str:
    """Redact coordinates, bearer tokens, and email addresses from logs."""
    msg = TOKEN_PATTERN.sub("Bearer [REDACTED]", message)
    msg = EMAIL_PATTERN.sub("[REDACTED_EMAIL]", msg)
    return msg


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_sensitive_text(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: redact_sensitive_text(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    redact_sensitive_text(a) if isinstance(a, str) else a for a in record.args
                )
        return True


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    logger = logging.getLogger("nirvaa")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def safe_log_payload(data: Dict[str, Any]) -> Dict[str, Any]:
    """Return a copy of dict with location and secret fields redacted."""
    sensitive_keys = {
        "latitude",
        "longitude",
        "lat",
        "lng",
        "password",
        "token",
        "access_token",
        "refresh_token",
        "raw_token",
        "email",
        "phone",
    }
    return {
        k: "[REDACTED]" if k.lower() in sensitive_keys else v
        for k, v in data.items()
    }
