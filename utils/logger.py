"""
Centralized logging configuration.

Provides a simple, production-style logging setup that can easily be
extended for file logging or structured logging if needed.
"""

from __future__ import annotations

import logging
from logging import Logger

_LOGGING_INITIALIZED = False


def init_logging(level: int = logging.INFO) -> None:
    """Initialize root logging configuration once."""

    global _LOGGING_INITIALIZED
    if _LOGGING_INITIALIZED:
        return

    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    _LOGGING_INITIALIZED = True


def get_logger(name: str) -> Logger:
    """Return a module-scoped logger."""

    return logging.getLogger(name)


