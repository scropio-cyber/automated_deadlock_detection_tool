"""
Banker's Algorithm implementation for safety checking and safe sequence
computation in a multi-instance resource environment.

This module is intentionally generic so it can be used both for current
state evaluation and for hypothetical \"what-if\" scenarios in the
Resolution Simulator and Forecast Mode.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class BankersState:
    """
    Canonical form of inputs to the Banker's Algorithm.

    - `available`: resource -> available instances
    - `max_demand`: process -> (resource -> max instances)
    - `allocation`: process -> (resource -> currently allocated instances)
    """

    available: Dict[str, int]
    max_demand: Dict[str, Dict[str, int]]
    allocation: Dict[str, Dict[str, int]]

    @property
    def need(self) -> Dict[str, Dict[str, int]]:
        need: Dict[str, Dict[str, int]] = {}
        for pid, max_res in self.max_demand.items():
            alloc_res = self.allocation.get(pid, {})
            need[pid] = {rid: max_res.get(rid, 0) - alloc_res.get(rid, 0) for rid in max_res}
        return need


def is_safe_state(state: BankersState) -> Tuple[bool, List[str]]:
    """
    Standard Banker's safety algorithm.

    Returns: (is_safe, safe_sequence)
    """

    work = dict(state.available)
    finish: Dict[str, bool] = {pid: False for pid in state.max_demand}
    need = state.need

    safe_sequence: List[str] = []

    while True:
        made_progress = False
        for pid, need_res in need.items():
            if finish[pid]:
                continue
            # Check if this process's remaining needs can be satisfied
            if all(need_res.get(rid, 0) <= work.get(rid, 0) for rid in need_res):
                # Simulate running this process to completion
                alloc_res = state.allocation.get(pid, {})
                for rid, alloc in alloc_res.items():
                    work[rid] = work.get(rid, 0) + alloc
                finish[pid] = True
                safe_sequence.append(pid)
                made_progress = True
        if not made_progress:
            break

    is_safe = all(finish.values())
    return is_safe, safe_sequence


def find_unsafe_causes(state: BankersState) -> List[str]:
    """
    Heuristic helper (non-standard extension) that explains WHY
    the system is unsafe by listing processes that could not
    be safely scheduled given current `available`.

    This supports the Explanation Engine and Forecast Mode.
    """

    work = dict(state.available)
    finish: Dict[str, bool] = {pid: False for pid in state.max_demand}
    need = state.need

    # Run a truncated safety check to see where we get stuck.
    while True:
        made_progress = False
        for pid, need_res in need.items():
            if finish[pid]:
                continue
            if all(need_res.get(rid, 0) <= work.get(rid, 0) for rid in need_res):
                alloc_res = state.allocation.get(pid, {})
                for rid, alloc in alloc_res.items():
                    work[rid] = work.get(rid, 0) + alloc
                finish[pid] = True
                made_progress = True
        if not made_progress:
            break

    # Processes that are still False in `finish` are contributing to unsafety.
    blocked = [pid for pid, done in finish.items() if not done]
    return blocked


