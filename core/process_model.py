"""
Process model for the Automated Deadlock Detection Tool.

Defines immutable, dataclass-based process representations.
This module defines immutable, dataclass-based representations of processes
and their resource interactions. It is intentionally free of any UI concerns
so it can be reused in services or tests.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set


@dataclass(frozen=True)
class Process:
    """
    Represents an OS-like process in the resource allocation model.

    Attributes:
        pid: Logical identifier (e.g., "P1").
        name: Optional human-readable name.
        priority: Optional priority hint for scheduling/analysis.
        held_resources: Mapping of resource ID -> instances currently held.
        requested_resources: Mapping of resource ID -> instances requested.
    """

    pid: str
    name: str | None = None
    priority: int | None = None
    held_resources: Dict[str, int] = field(default_factory=dict)
    requested_resources: Dict[str, int] = field(default_factory=dict)

    def holds(self, resource_id: str) -> int:
        """Return how many instances of `resource_id` this process holds."""

        return self.held_resources.get(resource_id, 0)

    def requests(self, resource_id: str) -> int:
        """Return how many instances of `resource_id` this process requests."""

        return self.requested_resources.get(resource_id, 0)


def to_process_map(processes: List[Process]) -> Dict[str, Process]:
    """Utility to obtain a mapping pid -> Process, validating uniqueness."""

    result: Dict[str, Process] = {}
    for p in processes:
        if p.pid in result:
            raise ValueError(f"Duplicate process id detected: {p.pid}")
        result[p.pid] = p
    return result


def process_ids(processes: List[Process]) -> Set[str]:
    """Utility to obtain the set of all process IDs."""

    return {p.pid for p in processes}

