"""
Resource model for the Automated Deadlock Detection Tool.

Supports both single-instance and multi-instance resources.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Resource:
    """
    Static definition of a resource type.

    Attributes:
        rid: Logical identifier (e.g., "R1").
        name: Optional human-readable name.
        total_instances: Total copies of the resource in the system.
        preemptible: Whether the resource can be preempted (for resolution).
    """

    rid: str
    name: str | None = None
    total_instances: int = 1
    preemptible: bool = False

