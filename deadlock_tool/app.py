"""
Application bootstrap for the Automated Deadlock Detection Tool.

This module is used by `python -m deadlock_tool` and is responsible
only for wiring together configuration, logging, core services, and
the Tkinter UI.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import messagebox

from utils.config import AppConfig, load_config
from utils.logger import get_logger, init_logging
from ui.main_window import MainApplication


def run_app() -> None:
    """Start the Tkinter-based desktop application."""

    init_logging()
    logger = get_logger(__name__)

    try:
        config: AppConfig = load_config()
    except Exception as exc:  # noqa: BLE001
        # If config loading fails, log to stderr and continue with defaults.
        print(f"Failed to load config: {exc}", file=sys.stderr)
        config = AppConfig()

    logger.info("Starting Automated Deadlock Detection Tool")

    root = tk.Tk()
    root.title("Automated Deadlock Detection Tool")

    app = MainApplication(root, config=config)

    def handle_exception(exc_type, exc_value, exc_traceback):
        logger.exception("Uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))
        messagebox.showerror("Unexpected Error", str(exc_value))

    sys.excepthook = handle_exception

    root.mainloop()


