"""
Execution History panel.

Displays log of all detection, prediction, and simulation operations.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from persistence import HistoryRepository


class HistoryPanel(ttk.Frame):
    """Panel displaying execution history."""

    def __init__(self, master: tk.Misc, history_repo: HistoryRepository) -> None:
        super().__init__(master)
        self.history_repo = history_repo
        self._create_widgets()
        self.refresh()

    def _create_widgets(self) -> None:
        """Create history panel widgets."""
        # Header
        header_frame = ttk.Frame(self)
        header_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(header_frame, text="Execution History", font=("Arial", 12, "bold")).pack(side=tk.LEFT)
        ttk.Button(header_frame, text="Refresh", command=self.refresh).pack(side=tk.RIGHT, padx=5)

        # History list
        list_frame = ttk.Frame(self)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Treeview for history entries
        columns = ("timestamp", "action", "summary")
        self.history_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            height=15,
        )
        self.history_tree.heading("timestamp", text="Timestamp")
        self.history_tree.heading("action", text="Action")
        self.history_tree.heading("summary", text="Summary")
        self.history_tree.column("timestamp", width=150)
        self.history_tree.column("action", width=120)
        self.history_tree.column("summary", width=400)
        self.history_tree.pack(fill=tk.BOTH, expand=True)

        # Scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.history_tree.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.history_tree.config(yscrollcommand=scrollbar.set)

    def refresh(self) -> None:
        """Refresh history list from database."""
        # Clear existing items
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        # Load from database
        entries = self.history_repo.get_recent(limit=100)
        for entry in entries:
            timestamp = entry.get("created_at", "")
            action = entry.get("action_type", "")
            summary = entry.get("result_summary", "")
            self.history_tree.insert("", tk.END, values=(timestamp, action, summary))

    def add_entry(self, action_type: str, summary: str) -> None:
        """Add a new history entry (will be saved to DB by service layer)."""
        self.refresh()

