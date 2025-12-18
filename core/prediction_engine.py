"""
Prediction engine and Deadlock Probability Index (DPI).

This module implements the Deadlock Forecast Mode, which attempts to
estimate how close the system is to a deadlock even before a full
cycle has materialized in the Wait-For Graph.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .deadlock_detector import DeadlockDetector, DeadlockAnalysis
from .graph_engine import ResourceAllocationGraph
from .process_model import Process
from .resource_model import Resource


@dataclass
class PredictionResult:
    """
    Result of a deadlock prediction run.

    Attributes:
        dpi: Deadlock Probability Index in [0.0, 1.0].
        risk_level: "SAFE", "RISK", or "CRITICAL".
        analysis: The underlying deadlock analysis for the current state.
        notes: Human-readable summary string for quick display.
    """

    dpi: float
    risk_level: str
    analysis: DeadlockAnalysis
    notes: str


class PredictionEngine:
    """
    Deadlock forecast engine (NOVEL FEATURE).

    Combines structural information from the WFG and safety margin
    from Banker's Algorithm to compute a Deadlock Probability Index.
    """

    @classmethod
    def predict(
        cls,
        processes: List[Process],
        resources: List[Resource],
    ) -> PredictionResult:
        analysis = DeadlockDetector.analyze(processes, resources)

        # If already deadlocked, DPI is 1.0 and risk is CRITICAL.
        if analysis.is_deadlocked:
            return PredictionResult(
                dpi=1.0,
                risk_level="CRITICAL",
                analysis=analysis,
                notes="System is already in deadlock; DPI = 1.0.",
            )

        # Build WFG for structural risk estimation.
        rag = ResourceAllocationGraph.from_state(processes, resources)
        wfg = rag.to_wait_for_graph()
        out_degrees = [len(neigh) for neigh in wfg.values()]

        if not out_degrees:
            structural_risk = 0.0
        else:
            max_out = max(out_degrees)
            avg_out = sum(out_degrees) / len(out_degrees)
            # Heuristic: more outgoing waits -> higher risk of forming cycles.
            structural_risk = min(1.0, 0.6 * (max_out / max(1, len(wfg))) + 0.4 * (avg_out / max(1, len(wfg))))

        # Safety margin: if the system is safe according to Banker, risk is moderated.
        if analysis.safe_state:
            dpi = structural_risk * 0.5
        else:
            # Unsafe but not yet deadlocked – high risk.
            dpi = min(1.0, 0.7 + structural_risk * 0.3)

        if dpi < 0.3:
            risk_level = "SAFE"
            notes = "System is in a safe region; probability of deadlock is low."
        elif dpi < 0.7:
            risk_level = "RISK"
            notes = "System is at elevated risk; monitor resource waits and consider reordering."
        else:
            risk_level = "CRITICAL"
            notes = "System is close to deadlock; proactive resolution is recommended."

        return PredictionResult(
            dpi=dpi,
            risk_level=risk_level,
            analysis=analysis,
            notes=notes,
        )


