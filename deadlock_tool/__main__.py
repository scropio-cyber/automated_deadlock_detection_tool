"""
Module entry point.

Allows the application to be launched via:

    python -m deadlock_tool
"""

from __future__ import annotations

from .app import run_app


if __name__ == "__main__":
    run_app()


