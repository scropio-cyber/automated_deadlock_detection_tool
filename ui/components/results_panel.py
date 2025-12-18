"""
Deadlock Detection Results panel.

Displays analysis results, Coffman conditions, cycles, and explanations.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from core.explanation_engine import ExplanationBundle
from ui.theme_manager import Theme


class ResultsPanel(ttk.Frame):
    """Panel displaying deadlock detection results."""

    def __init__(self, master: tk.Misc, theme: Theme) -> None:
        super().__init__(master)
        self.theme = theme
        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create results panel widgets."""
        # Notebook for different result views
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Summary tab
        summary_frame = ttk.Frame(notebook)
        notebook.add(summary_frame, text="Summary")

        summary_scroll = tk.Scrollbar(summary_frame)
        summary_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.summary_text = tk.Text(
            summary_frame,
            wrap=tk.WORD,
            yscrollcommand=summary_scroll.set,
            height=10,
        )
        self.summary_text.pack(fill=tk.BOTH, expand=True)
        summary_scroll.config(command=self.summary_text.yview)

        # Coffman Conditions tab
        coffman_frame = ttk.Frame(notebook)
        notebook.add(coffman_frame, text="Coffman Conditions")

        coffman_scroll = tk.Scrollbar(coffman_frame)
        coffman_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.coffman_text = tk.Text(
            coffman_frame,
            wrap=tk.WORD,
            yscrollcommand=coffman_scroll.set,
            height=10,
        )
        self.coffman_text.pack(fill=tk.BOTH, expand=True)
        coffman_scroll.config(command=self.coffman_text.yview)

        # Cycles tab
        cycles_frame = ttk.Frame(notebook)
        notebook.add(cycles_frame, text="Cycles")

        cycles_scroll = tk.Scrollbar(cycles_frame)
        cycles_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.cycles_text = tk.Text(
            cycles_frame,
            wrap=tk.WORD,
            yscrollcommand=cycles_scroll.set,
            height=10,
        )
        self.cycles_text.pack(fill=tk.BOTH, expand=True)
        cycles_scroll.config(command=self.cycles_text.yview)

        # Banker's Algorithm tab
        bankers_frame = ttk.Frame(notebook)
        notebook.add(bankers_frame, text="Banker's Algorithm")

        bankers_scroll = tk.Scrollbar(bankers_frame)
        bankers_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.bankers_text = tk.Text(
            bankers_frame,
            wrap=tk.WORD,
            yscrollcommand=bankers_scroll.set,
            height=10,
        )
        self.bankers_text.pack(fill=tk.BOTH, expand=True)
        bankers_scroll.config(command=self.bankers_text.yview)

        # Resolution tab
        resolution_frame = ttk.Frame(notebook)
        notebook.add(resolution_frame, text="Resolution Suggestions")

        resolution_scroll = tk.Scrollbar(resolution_frame)
        resolution_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        self.resolution_text = tk.Text(
            resolution_frame,
            wrap=tk.WORD,
            yscrollcommand=resolution_scroll.set,
            height=10,
        )
        self.resolution_text.pack(fill=tk.BOTH, expand=True)
        resolution_scroll.config(command=self.resolution_text.yview)

    def show_explanations(self, bundle: ExplanationBundle) -> None:
        """Display explanation bundle in the panel."""
        self.summary_text.delete(1.0, tk.END)
        self.summary_text.insert(1.0, bundle.summary)

        self.coffman_text.delete(1.0, tk.END)
        self.coffman_text.insert(1.0, bundle.coffman_explanation)

        self.cycles_text.delete(1.0, tk.END)
        self.cycles_text.insert(1.0, bundle.cycle_explanation)

        self.bankers_text.delete(1.0, tk.END)
        self.bankers_text.insert(1.0, bundle.bankers_explanation)

        self.resolution_text.delete(1.0, tk.END)
        self.resolution_text.insert(1.0, bundle.resolution_hint)

