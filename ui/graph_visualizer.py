"""
Canvas-based visualization for Resource Allocation and Wait-For Graphs.

This implementation focuses on clarity and animated highlighting of
deadlock cycles and risk levels rather than on complex physics layouts.
"""

from __future__ import annotations

import itertools
import math
import tkinter as tk
from dataclasses import dataclass
from typing import Dict, List, Tuple

from core.deadlock_detector import DeadlockAnalysis
from core.graph_engine import ResourceAllocationGraph
from core.process_model import Process
from core.resource_model import Resource
from ui.theme_manager import Theme


@dataclass
class NodeVisual:
    node_id: str
    x: float
    y: float
    radius: float
    is_process: bool


class GraphVisualizer(tk.Canvas):
    """Lightweight animated graph visualizer."""

    def __init__(self, master: tk.Misc, theme: Theme, **kwargs) -> None:
        super().__init__(master, background=theme.background, highlightthickness=0, **kwargs)
        self.theme = theme
        self._nodes: Dict[str, NodeVisual] = {}
        self._cycle_nodes: List[str] = []
        self._pulse_state = 0

    def render(
        self,
        processes: List[Process],
        resources: List[Resource],
        analysis: DeadlockAnalysis,
    ) -> None:
        """Render the current snapshot and analysis."""

        self.delete("all")
        self._nodes.clear()
        self._cycle_nodes = list(itertools.chain.from_iterable(analysis.wfg_cycles)) if analysis.wfg_cycles else []

        width = max(self.winfo_width(), 400)
        height = max(self.winfo_height(), 300)

        # Layout: processes on top row, resources on bottom row.
        proc_y = height * 0.3
        res_y = height * 0.7
        radius = 20

        for idx, p in enumerate(processes):
            x = (idx + 1) * width / (len(processes) + 1)
            self._nodes[p.pid] = NodeVisual(node_id=p.pid, x=x, y=proc_y, radius=radius, is_process=True)

        for idx, r in enumerate(resources):
            x = (idx + 1) * width / (len(resources) + 1)
            self._nodes[r.rid] = NodeVisual(node_id=r.rid, x=x, y=res_y, radius=radius, is_process=False)

        rag = ResourceAllocationGraph.from_state(processes, resources)

        # Draw edges first
        for src, targets in rag.edges.items():
            for dst in targets:
                if src in self._nodes and dst in self._nodes:
                    self._draw_arrow(self._nodes[src], self._nodes[dst], analysis)

        # Draw nodes on top
        for node in self._nodes.values():
            self._draw_node(node, analysis)

        if self._cycle_nodes:
            self._pulse_state = 0
            self.after(200, self._pulse_cycle_nodes)

    def _draw_node(self, node: NodeVisual, analysis: DeadlockAnalysis) -> None:
        x, y, r = node.x, node.y, node.radius
        outline = self.theme.accent_safe
        if analysis.is_deadlocked and node.node_id in self._cycle_nodes:
            outline = self.theme.accent_deadlock
        elif not analysis.safe_state:
            outline = self.theme.accent_risk

        fill = self.theme.background
        self.create_oval(x - r, y - r, x + r, y + r, outline=outline, width=2, fill=fill)

        label = node.node_id
        self.create_text(x, y, text=label, fill=self.theme.foreground)

    def _draw_arrow(self, src: NodeVisual, dst: NodeVisual, analysis: DeadlockAnalysis) -> None:
        # Simple straight-line arrow between node centers.
        x1, y1 = src.x, src.y
        x2, y2 = dst.x, dst.y
        color = self.theme.foreground
        if analysis.is_deadlocked and src.node_id in self._cycle_nodes and dst.node_id in self._cycle_nodes:
            color = self.theme.accent_deadlock
        elif not analysis.safe_state:
            color = self.theme.accent_risk

        self.create_line(x1, y1, x2, y2, arrow=tk.LAST, fill=color)

    def _pulse_cycle_nodes(self) -> None:
        """Simple pulsing animation for nodes in a detected deadlock cycle."""

        if not self._cycle_nodes or not self._nodes:
            return

        self._pulse_state = (self._pulse_state + 1) % 2

        # Simply toggle the outline width for cycle nodes to create a pulse effect.
        for item in self.find_all():
            self.itemconfig(item, width=1)

        for node_id in self._cycle_nodes:
            node = self._nodes.get(node_id)
            if not node:
                continue
            x, y, r = node.x, node.y, node.radius
            # Draw an extra ring to highlight
            self.create_oval(
                x - r - 3,
                y - r - 3,
                x + r + 3,
                y + r + 3,
                outline=self.theme.accent_deadlock,
                width=2 if self._pulse_state else 0,
            )

        self.after(200, self._pulse_cycle_nodes)


