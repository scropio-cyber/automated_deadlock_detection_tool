"""
Deadlock Tool top-level package.

This package exposes a high-level API and provides the module-based
entry point for running the Tkinter application:

    python -m deadlock_tool
"""

from __future__ import annotations

from .app import run_app

__all__ = ["run_app"]


