"""
Repository pattern implementation for data access.

Each repository handles CRUD operations for a specific entity type.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import List, Optional

from core.process_model import Process
from core.resource_model import Resource
from core.snapshot_model import SystemSnapshot
from core.deadlock_detector import DeadlockAnalysis
from core.prediction_engine import PredictionResult
from persistence.database import Database


class ProcessRepository:
    """Repository for Process entities."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, process: Process) -> int:
        """Create a process and return its database ID."""
        cursor = self.db.execute(
            "INSERT INTO processes (pid, name, priority) VALUES (?, ?, ?)",
            (process.pid, process.name, process.priority),
        )
        self.db.commit()
        return cursor.lastrowid

    def get_by_pid(self, pid: str) -> Optional[dict]:
        """Get process by PID."""
        cursor = self.db.execute("SELECT * FROM processes WHERE pid = ?", (pid,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all(self) -> List[dict]:
        """Get all processes."""
        cursor = self.db.execute("SELECT * FROM processes ORDER BY pid")
        return [dict(row) for row in cursor.fetchall()]

    def delete(self, pid: str) -> None:
        """Delete a process by PID."""
        self.db.execute("DELETE FROM processes WHERE pid = ?", (pid,))
        self.db.commit()


class ResourceRepository:
    """Repository for Resource entities."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def create(self, resource: Resource) -> int:
        """Create a resource and return its database ID."""
        cursor = self.db.execute(
            "INSERT INTO resources (rid, name, total_instances, preemptible) VALUES (?, ?, ?, ?)",
            (resource.rid, resource.name, resource.total_instances, 1 if resource.preemptible else 0),
        )
        self.db.commit()
        return cursor.lastrowid

    def get_by_rid(self, rid: str) -> Optional[dict]:
        """Get resource by RID."""
        cursor = self.db.execute("SELECT * FROM resources WHERE rid = ?", (rid,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_all(self) -> List[dict]:
        """Get all resources."""
        cursor = self.db.execute("SELECT * FROM resources ORDER BY rid")
        return [dict(row) for row in cursor.fetchall()]

    def delete(self, rid: str) -> None:
        """Delete a resource by RID."""
        self.db.execute("DELETE FROM resources WHERE rid = ?", (rid,))
        self.db.commit()


class SnapshotRepository:
    """Repository for SystemSnapshot entities."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.process_repo = ProcessRepository(db)
        self.resource_repo = ResourceRepository(db)

    def create(self, snapshot: SystemSnapshot) -> int:
        """Save a snapshot and return its database ID."""
        # Save processes and resources first
        process_ids_map: dict[str, int] = {}
        resource_ids_map: dict[str, int] = {}

        for process in snapshot.processes:
            existing = self.process_repo.get_by_pid(process.pid)
            if existing:
                process_ids_map[process.pid] = existing["id"]
            else:
                db_id = self.process_repo.create(process)
                process_ids_map[process.pid] = db_id

        for resource in snapshot.resources:
            existing = self.resource_repo.get_by_rid(resource.rid)
            if existing:
                resource_ids_map[resource.rid] = existing["id"]
            else:
                db_id = self.resource_repo.create(resource)
                resource_ids_map[resource.rid] = db_id

        # Save snapshot
        metadata_json = json.dumps(snapshot.metadata)
        cursor = self.db.execute(
            "INSERT INTO snapshots (name, metadata) VALUES (?, ?)",
            (snapshot.name, metadata_json),
        )
        snapshot_id = cursor.lastrowid

        # Save allocations
        for process in snapshot.processes:
            process_db_id = process_ids_map[process.pid]
            for rid, count in process.held_resources.items():
                if count > 0:
                    resource_db_id = resource_ids_map[rid]
                    self.db.execute(
                        "INSERT OR REPLACE INTO allocations (process_id, resource_id, instances) VALUES (?, ?, ?)",
                        (process_db_id, resource_db_id, count),
                    )

        # Save requests
        for process in snapshot.processes:
            process_db_id = process_ids_map[process.pid]
            for rid, count in process.requested_resources.items():
                if count > 0:
                    resource_db_id = resource_ids_map[rid]
                    self.db.execute(
                        "INSERT OR REPLACE INTO requests (process_id, resource_id, instances) VALUES (?, ?, ?)",
                        (process_db_id, resource_db_id, count),
                    )

        self.db.commit()
        return snapshot_id

    def get_by_id(self, snapshot_id: int) -> Optional[SystemSnapshot]:
        """Load a snapshot by ID."""
        cursor = self.db.execute("SELECT * FROM snapshots WHERE id = ?", (snapshot_id,))
        row = cursor.fetchone()
        if not row:
            return None

        # Load processes with allocations and requests
        processes = []
        process_cursor = self.db.execute(
            """
            SELECT p.*, 
                   GROUP_CONCAT(a.resource_id || ':' || a.instances) as allocations,
                   GROUP_CONCAT(r.resource_id || ':' || r.instances) as requests
            FROM processes p
            LEFT JOIN allocations a ON p.id = a.process_id
            LEFT JOIN requests r ON p.id = r.process_id
            GROUP BY p.id
            """
        )
        # Simplified: load all processes and reconstruct
        # For production, would need proper JOIN logic

        # For now, return None - full implementation would reconstruct snapshot
        return None

    def get_all(self) -> List[dict]:
        """Get all snapshots."""
        cursor = self.db.execute("SELECT * FROM snapshots ORDER BY created_at DESC")
        return [dict(row) for row in cursor.fetchall()]


class AnalysisRepository:
    """Repository for analysis results."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def create(
        self,
        snapshot_id: int,
        analysis: DeadlockAnalysis,
        prediction: PredictionResult,
    ) -> int:
        """Save analysis results."""
        safe_sequence_json = json.dumps(analysis.safe_sequence)
        wfg_cycles_json = json.dumps(analysis.wfg_cycles)

        cursor = self.db.execute(
            """
            INSERT INTO analyses (
                snapshot_id, is_deadlocked, dpi, risk_level, safe_state,
                safe_sequence, wfg_cycles,
                coffman_mutual_exclusion, coffman_hold_and_wait,
                coffman_no_preemption, coffman_circular_wait
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_id,
                1 if analysis.is_deadlocked else 0,
                prediction.dpi,
                prediction.risk_level,
                1 if analysis.safe_state else 0,
                safe_sequence_json,
                wfg_cycles_json,
                1 if analysis.coffman.mutual_exclusion else 0,
                1 if analysis.coffman.hold_and_wait else 0,
                1 if analysis.coffman.no_preemption else 0,
                1 if analysis.coffman.circular_wait else 0,
            ),
        )
        self.db.commit()
        return cursor.lastrowid

    def get_by_snapshot_id(self, snapshot_id: int) -> Optional[dict]:
        """Get analysis for a snapshot."""
        cursor = self.db.execute("SELECT * FROM analyses WHERE snapshot_id = ? ORDER BY created_at DESC LIMIT 1", (snapshot_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


class HistoryRepository:
    """Repository for execution history."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def create(
        self,
        snapshot_id: Optional[int],
        action_type: str,
        action_details: dict,
        result_summary: str,
    ) -> int:
        """Record a history entry."""
        details_json = json.dumps(action_details)
        cursor = self.db.execute(
            "INSERT INTO history (snapshot_id, action_type, action_details, result_summary) VALUES (?, ?, ?, ?)",
            (snapshot_id, action_type, details_json, result_summary),
        )
        self.db.commit()
        return cursor.lastrowid

    def get_recent(self, limit: int = 50) -> List[dict]:
        """Get recent history entries."""
        cursor = self.db.execute(
            "SELECT * FROM history ORDER BY created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]

