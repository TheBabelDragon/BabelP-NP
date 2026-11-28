"""Clique decision problem."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

from .registry import ComplexityClass, ProblemIdentity, ProblemSpec, default_registry
from .graph_coloring import Graph


def verify_clique(graph: Graph, vertices: Sequence[int], k: int) -> bool:
    if len(vertices) != k:
        return False
    s = set(vertices)
    if len(s) != k:
        return False
    if any(v < 0 or v >= graph.num_vertices for v in vertices):
        return False
    edge_set = {frozenset(e) for e in graph.edges}
    for i, u in enumerate(vertices):
        for v in vertices[i + 1 :]:
            if frozenset((u, v)) not in edge_set:
                return False
    return True


CLIQUE_IDENTITY = ProblemIdentity(
    name="Clique",
    version="0.1.0",
    description="Does a graph contain a clique of size k?",
    complexity=ComplexityClass.NP_COMPLETE,
    source_reference="Karp (1972)",
)


def _register() -> None:
    def serialize(inst: Dict[str, Any]) -> str:
        return json.dumps(inst, sort_keys=True)

    def deserialize(s: str) -> Dict[str, Any]:
        return json.loads(s)

    def verify(inst: Dict[str, Any], witness: Sequence[int]) -> bool:
        g = Graph.from_dict(inst["graph"])
        return verify_clique(g, witness, inst["k"])

    spec = ProblemSpec(
        identity=CLIQUE_IDENTITY,
        input_schema={
            "type": "object",
            "properties": {
                "graph": {"type": "object"},
                "k": {"type": "integer", "minimum": 1},
            },
        },
        witness_schema={"type": "array", "items": {"type": "integer"}},
        decision_semantics="YES iff graph has a clique of size k",
        serialize_instance=serialize,
        deserialize_instance=deserialize,
        verify_witness=verify,
        known_reductions=["Clique is NP-complete"],
    )
    default_registry.register(spec)


_register()


class CliqueProblem:
    identity = CLIQUE_IDENTITY
