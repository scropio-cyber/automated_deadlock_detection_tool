"""
Snapshot management service.

Handles CRUD operations for system snapshots.
"""

from __future__ import annotations

from core.snapshot_model import SystemSnapshot
from persistence import SnapshotRepository


class SnapshotService:
    """Service for snapshot management."""

    def __init__(self, snapshot_repo: SnapshotRepository) -> None:
        self.snapshot_repo = snapshot_repo

    def save_snapshot(self, snapshot: SystemSnapshot) -> int:
        """Save a snapshot and return its database ID."""
        return self.snapshot_repo.create(snapshot)

    def list_snapshots(self) -> list[dict]:
        """List all saved snapshots."""
        return self.snapshot_repo.get_all()

    def load_snapshot(self, snapshot_id: int) -> SystemSnapshot | None:
        """Load a snapshot by ID."""
        return self.snapshot_repo.get_by_id(snapshot_id)

