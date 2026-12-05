import logging
import re
import sys


class SecretRedactionFilter(logging.Filter):
    """Redact potential tokens, passwords, or secrets from log records."""

    _PATTERNS = (
        re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE),
        re.compile(
            r"((?:password|secret|token|api_key|encryption_key)\s*[=:]\s*)([^\s,;]+)",
            re.IGNORECASE,
        ),
    )

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern in self._PATTERNS:
                msg = pattern.sub(r"\1[REDACTED]", msg)
            record.msg = msg
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure structured application logging."""
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    root_logger = logging.getLogger()

    if not root_logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactionFilter())
        root_logger.addHandler(handler)

    root_logger.setLevel(numeric_level)
