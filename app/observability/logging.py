from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from typing import Any

from app.observability.context import tenant_id_var, trace_id_var

_BEARER = re.compile(r"(Bearer\s+)\S+", re.IGNORECASE)
_SENSITIVE = re.compile(
    r"(?i)(access[_-]?token|refresh[_-]?token|webhook[_-]?token|authorization)"
    r"([=: ]+)([^\s,;]+)"
)


def redact_text(value: str) -> str:
    value = _BEARER.sub(r"\1[REDACTED]", value)
    return _SENSITIVE.sub(r"\1\2[REDACTED]", value)


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.trace_id = trace_id_var.get()
        record.tenant_id = tenant_id_var.get()
        if isinstance(record.msg, str):
            record.msg = redact_text(record.msg)
        if isinstance(record.args, tuple):
            record.args = tuple(
                redact_text(item) if isinstance(item, str) else item for item in record.args
            )
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": redact_text(record.getMessage()),
            "trace_id": getattr(record, "trace_id", ""),
            "tenant_id": getattr(record, "tenant_id", None),
        }
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging() -> None:
    root = logging.getLogger()
    if any(getattr(handler, "architecture_sample", False) for handler in root.handlers):
        return
    handler = logging.StreamHandler()
    handler.architecture_sample = True  # type: ignore[attr-defined]
    handler.addFilter(ContextFilter())
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(logging.INFO)
