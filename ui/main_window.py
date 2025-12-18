"""
Main Tkinter window - Production-grade redesign.

Professional layout with clear separation of concerns:
- Dashboard (overview)
- Resource & Process Manager
- Graph Visualization
- Results Panel
- History Panel
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox

from core import (
    PredictionEngine,
    SystemSnapshot,
    ExplanationEngine,
    DeadlockDetector,
)
from core.process_model import Process
from core.resource_model import Resource
from persistence import get_database
from persistence.repositories import AnalysisRepository, HistoryRepository
from services import DeadlockService, SnapshotService
from ui.components import Dashboard, ResourceManager, ResultsPanel, HistoryPanel
from ui.graph_visualizer import GraphVisualizer
from ui.theme_manager import get_theme
from utils.config import AppConfig
from utils.logger import get_logger


class MainApplication(ttk.Frame):
    """Root application frame with professional layout."""

    def __init__(self, master: tk.Misc, config: AppConfig) -> None:
        super().__init__(master)
        self.master = master
        self.config = config
        self.logger = get_logger(__name__)

        # Initialize database and services
        self.db = get_database()
        from persistence.repositories import SnapshotRepository

        self.analysis_repo = AnalysisRepository(self.db)
        self.history_repo = HistoryRepository(self.db)
        snapshot_repo = SnapshotRepository(self.db)
        self.snapshot_service = SnapshotService(snapshot_repo)
        self.deadlock_service = DeadlockService(self.analysis_repo, self.history_repo)

        self.theme = get_theme(config.theme)
        self.current_snapshot: SystemSnapshot | None = None

        self._configure_root()
        self._create_widgets()
        self._load_sample_scenario()

    def _configure_root(self) -> None:
        """Configure root window."""
        self.master.geometry(f"{self.config.window_width}x{self.config.window_height}")
        self.master.configure(bg=self.theme.background)

        style = ttk.Style(self.master)
        style.theme_use("clam")
        style.configure("TFrame", background=self.theme.background)
        style.configure("TLabel", background=self.theme.background, foreground=self.theme.foreground)
        style.configure("TNotebook", background=self.theme.background)
        style.configure("TNotebook.Tab", padding=[10, 5])

        # Menu bar
        menu_bar = tk.Menu(self.master)
        self.master.config(menu=menu_bar)

        # File menu
        file_menu = tk.Menu(menu_bar, tearoff=0)
        file_menu.add_command(label="New Snapshot", command=self._new_snapshot)
        file_menu.add_command(label="Save Snapshot", command=self._save_snapshot)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.master.quit)
        menu_bar.add_cascade(label="File", menu=file_menu)

        # View menu
        view_menu = tk.Menu(menu_bar, tearoff=0)
        view_menu.add_command(label="Light Theme", command=lambda: self._switch_theme("light"))
        view_menu.add_command(label="Dark Theme", command=lambda: self._switch_theme("dark"))
        menu_bar.add_cascade(label="View", menu=view_menu)

        # Tools menu
        tools_menu = tk.Menu(menu_bar, tearoff=0)
        tools_menu.add_command(label="Analyze Current Snapshot", command=self._analyze_current)
        tools_menu.add_command(label="Clear All", command=self._clear_all)
        menu_bar.add_cascade(label="Tools", menu=tools_menu)

    def _create_widgets(self) -> None:
        """Create main UI widgets."""
        self.pack(fill=tk.BOTH, expand=True)

        # Top: Dashboard
        self.dashboard = Dashboard(self, theme=self.theme)
        self.dashboard.pack(side=tk.TOP, fill=tk.X, padx=5, pady=5)

        # Main content area: PanedWindow for resizable sections
        main_paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Left pane: Resource Manager
        left_frame = ttk.Frame(main_paned)
        main_paned.add(left_frame, weight=1)

        self.resource_manager = ResourceManager(left_frame, on_snapshot_change=self._on_snapshot_change)
        self.resource_manager.pack(fill=tk.BOTH, expand=True)

        # Right pane: Graph and Results
        right_paned = ttk.PanedWindow(main_paned, orient=tk.VERTICAL)
        main_paned.add(right_paned, weight=2)

        # Graph visualization
        graph_frame = ttk.LabelFrame(right_paned, text="Resource Allocation Graph")
        graph_frame.pack(fill=tk.BOTH, expand=True)

        self.graph_canvas = GraphVisualizer(graph_frame, theme=self.theme, height=400)
        self.graph_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        right_paned.add(graph_frame, weight=2)

        # Results panel
        results_frame = ttk.Frame(right_paned)
        self.results_panel = ResultsPanel(results_frame, theme=self.theme)
        self.results_panel.pack(fill=tk.BOTH, expand=True)
        right_paned.add(results_frame, weight=1)

        # Bottom: History panel
        history_frame = ttk.LabelFrame(self, text="Execution History")
        history_frame.pack(side=tk.BOTTOM, fill=tk.BOTH, expand=False, padx=5, pady=5)

        self.history_panel = HistoryPanel(history_frame, self.history_repo)
        self.history_panel.pack(fill=tk.BOTH, expand=True)

        # Button frame
        button_frame = ttk.Frame(self)
        button_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        self.analyze_btn = ttk.Button(
            button_frame,
            text="Analyze Snapshot",
            command=self._analyze_current,
        )
        self.analyze_btn.pack(side=tk.LEFT, padx=5)
        
        reset_btn = ttk.Button(
            button_frame,
            text="Reset System",
            command=self._reset_system,
        )
        reset_btn.pack(side=tk.LEFT, padx=5)
        
        # Update button state
        self._update_analyze_button_state()

    def _switch_theme(self, name: str) -> None:
        """Switch between dark and light themes."""
        self.logger.info("Switching theme to %s", name)
        self.theme = get_theme(name)
        self.master.configure(bg=self.theme.background)
        # Note: Full theme refresh would require re-creating widgets

    def _on_snapshot_change(self) -> None:
        """Callback when processes/resources change."""
        processes, resources = self.resource_manager.get_processes_and_resources()
        if processes and resources:
            self.current_snapshot = SystemSnapshot(
                processes=processes,
                resources=resources,
                name="Current Configuration",
            )
        self._update_analyze_button_state()
    
    def _update_analyze_button_state(self) -> None:
        """Update Analyze button state based on prerequisites."""
        if hasattr(self, 'analyze_btn'):
            processes, resources = self.resource_manager.get_processes_and_resources()
            if processes and resources:
                self.analyze_btn.config(state=tk.NORMAL)
            else:
                self.analyze_btn.config(state=tk.DISABLED)
    
    def _reset_system(self) -> None:
        """Reset the entire system to initial state."""
        if messagebox.askyesno("Reset System", "This will clear all processes, resources, and analysis results. Continue?"):
            self._new_snapshot()
            # Clear dashboard
            self.dashboard.state_label.config(text="State: Not Analyzed", foreground="gray")
            self.dashboard.dpi_label.config(text="DPI: N/A")
            self.dashboard.risk_label.config(text="Risk: N/A")
            # Clear graph
            self.graph_canvas.delete("all")
            messagebox.showinfo("System Reset", "System has been reset to initial state.")

    def _analyze_current(self) -> None:
        """Analyze current snapshot."""
        processes, resources = self.resource_manager.get_processes_and_resources()

        if not processes:
            messagebox.showwarning("No Processes", "Please add at least one process.")
            return

        if not resources:
            messagebox.showwarning("No Resources", "Please add at least one resource.")
            return

        snapshot = SystemSnapshot(processes=processes, resources=resources, name="Current Analysis")
        self.current_snapshot = snapshot

        try:
            # Run analysis
            analysis, prediction, explanations = self.deadlock_service.analyze_snapshot(snapshot)

            # Update UI
            self.graph_canvas.render(processes, resources, analysis)
            self.results_panel.show_explanations(explanations)
            self.dashboard.update_from_prediction(prediction)

            # Save to database
            snapshot_id = self.snapshot_service.save_snapshot(snapshot)
            self.deadlock_service.analyze_snapshot(snapshot, save_to_db=True, snapshot_id=snapshot_id)

            # Refresh history
            self.history_panel.refresh()

            messagebox.showinfo("Analysis Complete", f"Analysis completed. DPI: {prediction.dpi:.2%}")

        except Exception as e:  # noqa: BLE001
            self.logger.exception("Error during analysis")
            messagebox.showerror("Analysis Error", f"An error occurred: {str(e)}")

    def _new_snapshot(self) -> None:
        """Create a new empty snapshot."""
        self.resource_manager.set_processes_and_resources([], [])
        self.current_snapshot = None
        self.graph_canvas.delete("all")
        # Clear results panel
        from core.explanation_engine import ExplanationBundle

        empty_bundle = ExplanationBundle(
            summary="No analysis available. Please add processes and resources, then click 'Analyze Snapshot'.",
            coffman_explanation="",
            cycle_explanation="",
            bankers_explanation="",
            prediction_explanation="",
            resolution_hint="",
        )
        self.results_panel.show_explanations(empty_bundle)

    def _save_snapshot(self) -> None:
        """Save current snapshot."""
        if not self.current_snapshot:
            messagebox.showinfo("No Snapshot", "No snapshot to save. Please analyze first.")
            return

        snapshot_id = self.snapshot_service.save_snapshot(self.current_snapshot)
        messagebox.showinfo("Saved", f"Snapshot saved with ID: {snapshot_id}")

    def _clear_all(self) -> None:
        """Clear all data."""
        if messagebox.askyesno("Confirm", "Clear all processes and resources?"):
            self._new_snapshot()

    def _load_sample_scenario(self) -> None:
        """Load a sample scenario for demonstration."""
        p1 = Process(pid="P1", held_resources={"R1": 1}, requested_resources={"R2": 1})
        p2 = Process(pid="P2", held_resources={"R2": 1}, requested_resources={"R1": 1})
        r1 = Resource(rid="R1", total_instances=1)
        r2 = Resource(rid="R2", total_instances=1)

        self.resource_manager.set_processes_and_resources([p1, p2], [r1, r2])
        self._on_snapshot_change()
