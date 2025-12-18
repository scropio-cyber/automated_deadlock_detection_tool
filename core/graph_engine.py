"""
Graph engine for Resource Allocation Graph (RAG) and Wait-For Graph (WFG).

This module centralizes all graph-related logic so that algorithms such
as deadlock detection, prediction, and simulation can share a consistent
view of the system state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from .process_model import Process, process_ids
from .resource_model import Resource


@dataclass
class ResourceAllocationGraph:
    """
    Resource Allocation Graph (RAG)

    - Nodes: processes (P) and resources (R)
    - Edges:
        P -> R  : process P requests R
        R -> P  : resource R is held/allocated to P
    """

    processes: Dict[str, Process]
    resources: Dict[str, Resource]

    # adjacency list from node -> list of neighbors
    edges: Dict[str, List[str]]

    @classmethod
    def from_state(
        cls, processes: List[Process], resources: List[Resource]
    ) -> "ResourceAllocationGraph":
        proc_map = {p.pid: p for p in processes}
        res_map = {r.rid: r for r in resources}
        edges: Dict[str, List[str]] = {**{p.pid: [] for p in processes}, **{r.rid: [] for r in resources}}

        # Build RAG edges based on held and requested resources
        for p in processes:
            for rid, count in p.held_resources.items():
                if count > 0 and rid in res_map:
                    edges[rid].append(p.pid)  # R -> P
            for rid, count in p.requested_resources.items():
                if count > 0 and rid in res_map:
                    edges[p.pid].append(rid)  # P -> R

        return cls(proc_map, res_map, edges)

    def to_wait_for_graph(self) -> Dict[str, Set[str]]:
        """
        Construct a Wait-For Graph (WFG) from this RAG.

        WFG:
        - Nodes: processes only
        - Edge P_i -> P_j if P_i is waiting on a resource currently held by P_j.
        """

        wfg: Dict[str, Set[str]] = {pid: set() for pid in self.processes}

        # For each process P_i, inspect its outgoing request edges P_i -> R_k
        for pid, proc in self.processes.items():
            for rid, req_count in proc.requested_resources.items():
                if req_count <= 0 or rid not in self.resources:
                    continue
                # Find processes holding rid
                for other_pid, other_proc in self.processes.items():
                    if other_pid == pid:
                        continue
                    if other_proc.held_resources.get(rid, 0) > 0:
                        wfg[pid].add(other_pid)

        return wfg


def find_cycles_in_directed_graph(adj: Dict[str, List[str]]) -> List[List[str]]:
    """
    Generic DFS-based cycle detection in a directed graph.

    Returns list of simple cycles (not guaranteed to be unique or
    minimal, but sufficient for explanation / visualization).
    """

    visited: Set[str] = set()
    on_stack: Set[str] = set()
    stack: List[str] = []
    cycles: List[List[str]] = []

    def dfs(node: str) -> None:
        visited.add(node)
        on_stack.add(node)
        stack.append(node)

        for nbr in adj.get(node, []):
            if nbr not in visited:
                dfs(nbr)
            elif nbr in on_stack:
                # Found a cycle. Extract the portion of stack from nbr onward.
                try:
                    idx = stack.index(nbr)
                    cycle = stack[idx:].copy()
                    cycles.append(cycle)
                except ValueError:
                    # Should not happen, but guard anyway.
                    continue

        stack.pop()
        on_stack.remove(node)

    for node in adj.keys():
        if node not in visited:
            dfs(node)

    return cycles


def find_cycles_in_wfg(wfg: Dict[str, Set[str]]) -> List[List[str]]:
    """
    Convenience wrapper to find cycles in a Wait-For Graph.
    """

    adj: Dict[str, List[str]] = {pid: list(neigh) for pid, neigh in wfg.items()}
    return find_cycles_in_directed_graph(adj)


