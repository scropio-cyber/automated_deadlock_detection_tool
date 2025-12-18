"""
Human-readable explanation engine for deadlock analysis.

Supports:
- Beginner mode: intuitive, low-jargon narrative.
- Advanced mode: explicit references to RAG, WFG, Coffman conditions,
  Banker's Algorithm, and DPI.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .deadlock_detector import CoffmanResult, DeadlockAnalysis
from .prediction_engine import PredictionResult


@dataclass
class ExplanationBundle:
    """Structured explanations grouped for UI and reporting."""

    summary: str
    coffman_explanation: str
    cycle_explanation: str
    bankers_explanation: str
    prediction_explanation: str
    resolution_hint: str


class ExplanationEngine:
    """Generates human-readable explanations from analysis artifacts."""

    @staticmethod
    def _describe_coffman(coffman: CoffmanResult, mode: str) -> str:
        parts: List[str] = []
        if mode == "beginner":
            parts.append("Deadlocks require four conditions to hold at the same time:")
        else:
            parts.append("Coffman conditions evaluated for this snapshot:")

        def flag(name: str, value: bool, plain: str) -> None:
            status = "YES" if value else "NO"
            parts.append(f"- {name}: {status} – {plain}")

        flag(
            "Mutual exclusion",
            coffman.mutual_exclusion,
            "resources are not freely shareable; one process can block others.",
        )
        flag(
            "Hold and wait",
            coffman.hold_and_wait,
            "some processes hold resources while waiting for more.",
        )
        flag(
            "No preemption",
            coffman.no_preemption,
            "resources are not forcibly taken away from processes.",
        )
        flag(
            "Circular wait",
            coffman.circular_wait,
            "there is a cycle of processes each waiting on the next.",
        )
        return "\n".join(parts)

    @staticmethod
    def _describe_cycles(analysis: DeadlockAnalysis, mode: str) -> str:
        if analysis.is_deadlocked and analysis.wfg_cycles:
            cycles_desc = []
            for cycle in analysis.wfg_cycles:
                chain = " → ".join(cycle + [cycle[0]])
                cycles_desc.append(f"Detected wait-for cycle: {chain}")
            header = "The system is in deadlock because:" if mode == "beginner" else "WFG cycles:"
            return header + "\n" + "\n".join(cycles_desc)
        if mode == "beginner":
            return "No circular wait was detected in the Wait-For Graph, so there is no deadlock at this moment."
        return "No cycles were detected in the Wait-For Graph; the system is not deadlocked."

    @staticmethod
    def _describe_bankers(analysis: DeadlockAnalysis, mode: str) -> str:
        if analysis.safe_state:
            if mode == "beginner":
                return "Banker's Algorithm finds a safe order to run all processes, so the system can avoid deadlock if it follows that order."
            seq = ", ".join(analysis.safe_sequence) if analysis.safe_sequence else "(no specific sequence)"
            return f"Banker's Algorithm reports a SAFE state with safe sequence: {seq}."
        # Unsafe
        blocked = ", ".join(analysis.unsafe_causes) if analysis.unsafe_causes else "multiple processes"
        if mode == "beginner":
            return (
                "Banker's Algorithm marks this state as UNSAFE: there is no order to finish all processes "
                f"without risking deadlock. Problematic processes include: {blocked}."
            )
        return (
            "Banker's Algorithm reports an UNSAFE state. The following processes could not complete under "
            f"the current available vector: {blocked}."
        )

    @staticmethod
    def _describe_prediction(prediction: PredictionResult, mode: str) -> str:
        dpi_pct = int(prediction.dpi * 100)
        if mode == "beginner":
            return (
                f"The Deadlock Probability Index (DPI) is {dpi_pct}%. "
                f"Risk level is {prediction.risk_level}. {prediction.notes}"
            )
        return (
            f"DPI={prediction.dpi:.2f} ({dpi_pct}%), risk={prediction.risk_level}. "
            f"Interpretation: {prediction.notes}"
        )

    @staticmethod
    def _suggest_resolution(analysis: DeadlockAnalysis, prediction: PredictionResult) -> str:
        if analysis.is_deadlocked and analysis.wfg_cycles:
            cycle = analysis.wfg_cycles[0]
            return (
                "To resolve this deadlock, you can preempt a resource or terminate any one process in the cycle: "
                + ", ".join(cycle)
                + ". Killing the lowest-priority or least-critical process is usually preferred."
            )
        if prediction.risk_level == "CRITICAL":
            return (
                "The system is close to deadlock. Consider reordering upcoming resource requests so that long chains "
                "of waits do not form, or proactively releasing rarely-used resources earlier."
            )
        if prediction.risk_level == "RISK":
            return (
                "Risk is elevated. Monitor processes that wait on many others and avoid granting large multi-resource "
                "requests simultaneously."
            )
        return "The system appears safe; no immediate resolution action is required."

    @classmethod
    def explain(
        cls,
        analysis: DeadlockAnalysis,
        prediction: PredictionResult,
        mode: str = "beginner",
    ) -> ExplanationBundle:
        """Create a structured set of explanations for UI and reports."""

        if analysis.is_deadlocked:
            summary = "System is in DEADLOCK: a circular wait exists in the Wait-For Graph."
        elif prediction.risk_level in ("CRITICAL", "RISK"):
            summary = f"System is not yet deadlocked but is at {prediction.risk_level} risk of deadlock."
        else:
            summary = "System is currently SAFE with low risk of deadlock."

        coffman_expl = cls._describe_coffman(analysis.coffman, mode)
        cycles_expl = cls._describe_cycles(analysis, mode)
        bankers_expl = cls._describe_bankers(analysis, mode)
        prediction_expl = cls._describe_prediction(prediction, mode)
        resolution_hint = cls._suggest_resolution(analysis, prediction)

        return ExplanationBundle(
            summary=summary,
            coffman_explanation=coffman_expl,
            cycle_explanation=cycles_expl,
            bankers_explanation=bankers_expl,
            prediction_explanation=prediction_expl,
            resolution_hint=resolution_hint,
        )


