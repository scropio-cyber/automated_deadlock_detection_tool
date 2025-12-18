"""
Dashboard component showing system overview.

Displays key metrics, current state, and quick actions.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from core.prediction_engine import PredictionResult
from ui.theme_manager import Theme


class Dashboard(ttk.Frame):
    """Dashboard showing system overview and metrics."""

    def __init__(self, master: tk.Misc, theme: Theme) -> None:
        super().__init__(master)
        self.theme = theme
        self._create_widgets()

    def _create_widgets(self) -> None:
        """Create dashboard widgets."""
        # Title
        title_label = ttk.Label(
            self,
            text="System Overview",
            font=("Arial", 14, "bold"),
        )
        title_label.pack(pady=10)

        # Metrics frame
        metrics_frame = ttk.Frame(self)
        metrics_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # State indicator
        self.state_frame = ttk.LabelFrame(metrics_frame, text="Current State")
        self.state_frame.pack(fill=tk.X, pady=5)

        self.state_label = ttk.Label(
            self.state_frame,
            text="State: Not Analyzed",
            font=("Arial", 12),
        )
        self.state_label.pack(pady=5)

        # DPI indicator
        self.dpi_frame = ttk.LabelFrame(metrics_frame, text="Deadlock Probability Index")
        self.dpi_frame.pack(fill=tk.X, pady=5)

        self.dpi_label = ttk.Label(
            self.dpi_frame,
            text="DPI: N/A",
            font=("Arial", 11),
        )
        self.dpi_label.pack(pady=5)

        # Risk level
        self.risk_frame = ttk.LabelFrame(metrics_frame, text="Risk Level")
        self.risk_frame.pack(fill=tk.X, pady=5)

        self.risk_label = ttk.Label(
            self.risk_frame,
            text="Risk: N/A",
            font=("Arial", 11),
        )
        self.risk_label.pack(pady=5)

    def update_from_prediction(self, prediction: PredictionResult) -> None:
        """Update dashboard with prediction results."""
        # Update state
        if prediction.analysis.is_deadlocked:
            state_text = "State: DEADLOCKED"
            state_color = self.theme.accent_deadlock
        elif prediction.risk_level == "CRITICAL":
            state_text = "State: CRITICAL RISK"
            state_color = self.theme.accent_deadlock
        elif prediction.risk_level == "RISK":
            state_text = "State: AT RISK"
            state_color = self.theme.accent_risk
        else:
            state_text = "State: SAFE"
            state_color = self.theme.accent_safe

        self.state_label.config(text=state_text, foreground=state_color)

        # Update DPI
        dpi_pct = int(prediction.dpi * 100)
        self.dpi_label.config(text=f"DPI: {dpi_pct}% ({prediction.dpi:.3f})")

        # Update risk
        self.risk_label.config(text=f"Risk: {prediction.risk_level}")

