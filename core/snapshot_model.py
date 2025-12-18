"""
System snapshot model.

Represents a complete view of processes and resources at a moment in time.
This is the primary input to detection, prediction, and simulation.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Dict, List

from .process_model import Process, to_process_map
from .resource_model import Resource


@dataclass(frozen=True)
class SystemSnapshot:
    """
    Immutable representation of the system state.

    Attributes:
        processes: List of processes participating in resource allocation.
        resources: List of resources available in the system.
        name: Optional scenario name.
        metadata: Arbitrary key/value metadata (e.g., created_by, notes).
    """

    processes: List[Process]
    resources: List[Resource]
    name: str | None = None
    metadata: Dict[str, str] = field(default_factory=dict)

    @property
    def process_map(self) -> Dict[str, Process]:
        return to_process_map(self.processes)

    @property
    def resource_map(self) -> Dict[str, Resource]:
        result: Dict[str, Resource] = {}
        for r in self.resources:
            if r.rid in result:
                raise ValueError(f"Duplicate resource id detected: {r.rid}")
            result[r.rid] = r
        return result

    def clone_with(self, **changes) -> "SystemSnapshot":
        """
        Create a shallowly modified copy of this snapshot.

        Used heavily in forecast/resolution simulations.
        """

        return replace(self, **changes)


