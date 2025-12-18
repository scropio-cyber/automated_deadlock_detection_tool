"""
Application configuration management.

For simplicity, this implementation keeps configuration in memory with
reasonable defaults. It can later be extended to load/save JSON or YAML
from disk without changing the public API.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AppConfig:
    """Lightweight container for user-facing configuration options."""

    theme: str = "dark"  # "dark" or "light"
    window_width: int = 1200
    window_height: int = 800


def load_config() -> AppConfig:
    """
    Load application configuration.

    Currently returns defaults; can be extended to read a config file.
    """

    return AppConfig()


