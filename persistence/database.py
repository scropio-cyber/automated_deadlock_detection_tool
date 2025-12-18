"""
Database connection and initialization.

Uses SQLite for simplicity and portability. Thread-safe connection handling
for GUI operations.
"""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)

# Thread-local storage for database connections
_local = threading.local()


class Database:
    """Thread-safe SQLite database wrapper."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._lock = threading.Lock()
        self._initialized = False

    def get_connection(self) -> sqlite3.Connection:
        """Get a thread-local database connection."""
        if not hasattr(_local, "connection") or _local.connection is None:
            _local.connection = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,
                timeout=10.0,
            )
            _local.connection.row_factory = sqlite3.Row
        return _local.connection

    def initialize(self) -> None:
        """Create database schema if it doesn't exist."""
        with self._lock:
            if self._initialized:
                return

            conn = self.get_connection()
            cursor = conn.cursor()

            # Create tables
            cursor.executescript("""
                -- Processes table
                CREATE TABLE IF NOT EXISTS processes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pid TEXT NOT NULL UNIQUE,
                    name TEXT,
                    priority INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                -- Resources table
                CREATE TABLE IF NOT EXISTS resources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    rid TEXT NOT NULL UNIQUE,
                    name TEXT,
                    total_instances INTEGER NOT NULL DEFAULT 1,
                    preemptible INTEGER NOT NULL DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                -- Allocations table (process holds resource)
                CREATE TABLE IF NOT EXISTS allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    process_id INTEGER NOT NULL,
                    resource_id INTEGER NOT NULL,
                    instances INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (process_id) REFERENCES processes(id) ON DELETE CASCADE,
                    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE,
                    UNIQUE(process_id, resource_id)
                );

                -- Requests table (process requests resource)
                CREATE TABLE IF NOT EXISTS requests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    process_id INTEGER NOT NULL,
                    resource_id INTEGER NOT NULL,
                    instances INTEGER NOT NULL DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (process_id) REFERENCES processes(id) ON DELETE CASCADE,
                    FOREIGN KEY (resource_id) REFERENCES resources(id) ON DELETE CASCADE,
                    UNIQUE(process_id, resource_id)
                );

                -- Snapshots table
                CREATE TABLE IF NOT EXISTS snapshots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT,
                    metadata TEXT,  -- JSON string
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                -- Analysis results table
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_id INTEGER NOT NULL,
                    is_deadlocked INTEGER NOT NULL DEFAULT 0,
                    dpi REAL,
                    risk_level TEXT,
                    safe_state INTEGER NOT NULL DEFAULT 0,
                    safe_sequence TEXT,  -- JSON array
                    wfg_cycles TEXT,  -- JSON array
                    coffman_mutual_exclusion INTEGER,
                    coffman_hold_and_wait INTEGER,
                    coffman_no_preemption INTEGER,
                    coffman_circular_wait INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (snapshot_id) REFERENCES snapshots(id) ON DELETE CASCADE
                );

                -- Execution history table
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    snapshot_id INTEGER,
                    action_type TEXT NOT NULL,  -- 'detection', 'prediction', 'simulation'
                    action_details TEXT,  -- JSON string
                    result_summary TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (snapshot_id) REFERENCES snapshots(id) ON DELETE SET NULL
                );

                -- Indexes for performance
                CREATE INDEX IF NOT EXISTS idx_allocations_process ON allocations(process_id);
                CREATE INDEX IF NOT EXISTS idx_allocations_resource ON allocations(resource_id);
                CREATE INDEX IF NOT EXISTS idx_requests_process ON requests(process_id);
                CREATE INDEX IF NOT EXISTS idx_requests_resource ON requests(resource_id);
                CREATE INDEX IF NOT EXISTS idx_analyses_snapshot ON analyses(snapshot_id);
                CREATE INDEX IF NOT EXISTS idx_history_snapshot ON history(snapshot_id);
                CREATE INDEX IF NOT EXISTS idx_history_created ON history(created_at);
            """)

            conn.commit()
            self._initialized = True
            logger.info("Database initialized at %s", self.db_path)

    def close(self) -> None:
        """Close all database connections."""
        if hasattr(_local, "connection") and _local.connection is not None:
            _local.connection.close()
            _local.connection = None

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute SQL with parameters."""
        conn = self.get_connection()
        return conn.execute(sql, params)

    def commit(self) -> None:
        """Commit current transaction."""
        conn = self.get_connection()
        conn.commit()


# Global database instance
_db_instance: Optional[Database] = None


def get_database(db_path: str | Path = "deadlock_tool.db") -> Database:
    """Get or create the global database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database(db_path)
        _db_instance.initialize()
    return _db_instance

