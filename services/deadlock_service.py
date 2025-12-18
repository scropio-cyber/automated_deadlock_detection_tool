"""
Deadlock detection and analysis service.

This service layer coordinates between core algorithms and persistence,
providing a clean API for the UI layer.
"""

from __future__ import annotations

from core import DeadlockDetector, PredictionEngine, ExplanationEngine
from core.deadlock_detector import DeadlockAnalysis
from core.explanation_engine import ExplanationBundle
from core.prediction_engine import PredictionResult
from core.process_model import Process
from core.resource_model import Resource
from core.snapshot_model import SystemSnapshot
from persistence import AnalysisRepository, HistoryRepository


class DeadlockService:
    """Service for deadlock detection and analysis operations."""

    def __init__(
        self,
        analysis_repo: AnalysisRepository,
        history_repo: HistoryRepository,
    ) -> None:
        self.analysis_repo = analysis_repo
        self.history_repo = history_repo

    def analyze_snapshot(
        self,
        snapshot: SystemSnapshot,
        save_to_db: bool = False,
        snapshot_id: int | None = None,
    ) -> tuple[DeadlockAnalysis, PredictionResult, ExplanationBundle]:
        """
        Analyze a snapshot for deadlock conditions.

        Returns:
            Tuple of (analysis, prediction, explanations)
        """
        # Run detection and prediction
        analysis = DeadlockDetector.analyze(snapshot.processes, snapshot.resources)
        prediction = PredictionEngine.predict(snapshot.processes, snapshot.resources)
        explanations = ExplanationEngine.explain(analysis, prediction, mode="advanced")

        # Save to database if requested
        if save_to_db and snapshot_id:
            self.analysis_repo.create(snapshot_id, analysis, prediction)
            self.history_repo.create(
                snapshot_id=snapshot_id,
                action_type="detection",
                action_details={"is_deadlocked": analysis.is_deadlocked, "dpi": prediction.dpi},
                result_summary=explanations.summary,
            )

        return analysis, prediction, explanations

    def predict_risk(
        self,
        processes: list[Process],
        resources: list[Resource],
    ) -> PredictionResult:
        """Get deadlock prediction for current state."""
        return PredictionEngine.predict(processes, resources)

