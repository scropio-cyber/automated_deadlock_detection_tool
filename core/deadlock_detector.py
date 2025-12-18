"""
Deadlock detection engine.

Responsibilities:
- Evaluate Coffman conditions dynamically.
- Use RAG and WFG to detect circular wait.
- Combine with Banker's Algorithm for safety analysis.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Set

from .bankers_algorithm import BankersState, find_unsafe_causes, is_safe_state
from .graph_engine import (
    ResourceAllocationGraph,
    find_cycles_in_directed_graph,
    find_cycles_in_wfg,
)
from .process_model import Process
from .resource_model import Resource


@dataclass
class CoffmanResult:
    mutual_exclusion: bool
    hold_and_wait: bool
    no_preemption: bool
    circular_wait: bool


@dataclass
class DeadlockAnalysis:
    is_deadlocked: bool
    coffman: CoffmanResult
    rag_cycles: List[List[str]]
    wfg_cycles: List[List[str]]
    safe_state: bool
    safe_sequence: List[str]
    unsafe_causes: List[str]


class DeadlockDetector:
    """
    High-level façade for deadlock detection.

    This class is deliberately stateless: callers pass in snapshots of
    processes/resources, and get back a rich `DeadlockAnalysis` object.
    """

    @staticmethod
    def evaluate_coffman_conditions(
        processes: List[Process],
        resources: List[Resource],
        rag: ResourceAllocationGraph,
    ) -> CoffmanResult:
        # Mutual exclusion: does any resource have only one instance?
        mutual_exclusion = any(r.total_instances == 1 for r in resources)

        # Hold-and-wait: does any process both hold and request resources?
        hold_and_wait = any(
            bool(p.held_resources) and bool(p.requested_resources) for p in processes
        )

        # No preemption: modeled as a policy here; typical OS lockable resources
        # are non-preemptible, so we treat it as true by default. A future
        # extension could take per-resource preemptibility flags.
        no_preemption = True

        # Circular wait: any cycle in WFG implies circular wait.
        wfg = rag.to_wait_for_graph()
        circular_wait = len(find_cycles_in_wfg(wfg)) > 0

        return CoffmanResult(
            mutual_exclusion=mutual_exclusion,
            hold_and_wait=hold_and_wait,
            no_preemption=no_preemption,
            circular_wait=circular_wait,
        )

    @staticmethod
    def _build_bankers_state(
        processes: List[Process],
        resources: List[Resource],
    ) -> BankersState:
        # For this tool, we approximate max_demand as (held + requested) per resource.
        max_demand: Dict[str, Dict[str, int]] = {}
        allocation: Dict[str, Dict[str, int]] = {}
        total_instances: Dict[str, int] = {r.rid: r.total_instances for r in resources}

        for p in processes:
            max_demand[p.pid] = {}
            allocation[p.pid] = {}
            for rid, count in p.held_resources.items():
                allocation[p.pid][rid] = count
                max_demand[p.pid][rid] = max(
                    count, p.requested_resources.get(rid, 0) + count
                )
            for rid, req in p.requested_resources.items():
                if rid not in max_demand[p.pid]:
                    max_demand[p.pid][rid] = req

        # available = total - allocated
        allocated_totals: Dict[str, int] = {rid: 0 for rid in total_instances}
        for alloc in allocation.values():
            for rid, count in alloc.items():
                allocated_totals[rid] += count

        available: Dict[str, int] = {
            rid: total_instances[rid] - allocated_totals[rid] for rid in total_instances
        }

        return BankersState(
            available=available,
            max_demand=max_demand,
            allocation=allocation,
        )

    @classmethod
    def analyze(
        cls,
        processes: List[Process],
        resources: List[Resource],
    ) -> DeadlockAnalysis:
        rag = ResourceAllocationGraph.from_state(processes, resources)

        coffman = cls.evaluate_coffman_conditions(processes, resources, rag)

        # RAG cycles (full bipartite graph) – useful for visualization.
        rag_cycles = find_cycles_in_directed_graph(rag.edges)

        # WFG cycles – OS textbook definition of deadlock.
        wfg = rag.to_wait_for_graph()
        wfg_cycles = find_cycles_in_wfg(wfg)

        # Banker's safety
        bankers_state = cls._build_bankers_state(processes, resources)
        safe_state, safe_sequence = is_safe_state(bankers_state)
        unsafe_causes = [] if safe_state else find_unsafe_causes(bankers_state)

        is_deadlocked = len(wfg_cycles) > 0

        return DeadlockAnalysis(
            is_deadlocked=is_deadlocked,
            coffman=coffman,
            rag_cycles=rag_cycles,
            wfg_cycles=wfg_cycles,
            safe_state=safe_state,
            safe_sequence=safe_sequence,
            unsafe_causes=unsafe_causes,
        )


