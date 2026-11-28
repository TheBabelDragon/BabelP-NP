"""Graph k-coloring problem."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Sequence, Tuple

from .registry import ComplexityClass, ProblemIdentity, ProblemSpec, default_registry


@dataclass
class Graph:
    num_vertices: int
    edges: List[Tuple[int, int]] = field(default_factory=list)  # 0-based

    def to_dict(self) -> Dict[str, Any]:
        return {"num_vertices": self.num_vertices, "edges": self.edges}

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Graph":
        return cls(d["num_vertices"], [tuple(e) for e in d["edges"]])


def verify_coloring(graph: Graph, coloring: Sequence[int], k: int) -> bool:
    """Verify that coloring is a proper k-coloring."""
    if len(coloring) != graph.num_vertices:
        return False
    if any(c < 0 or c >= k for c in coloring):
        return False
    for u, v in graph.edges:
        if coloring[u] == coloring[v]:
            return False
    return True


GRAPH_COLORING_IDENTITY = ProblemIdentity(
    name="GraphColoring",
    version="0.1.0",
    description="Does a graph admit a proper k-coloring?",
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
        return verify_coloring(g, witness, inst["k"])

    spec = ProblemSpec(
        identity=GRAPH_COLORING_IDENTITY,
        input_schema={
            "type": "object",
            "properties": {
                "graph": {"type": "object"},
                "k": {"type": "integer", "minimum": 1},
            },
        },
        witness_schema={"type": "array", "items": {"type": "integer"}},
        decision_semantics="YES iff graph is k-colorable",
        serialize_instance=serialize,
        deserialize_instance=deserialize,
        verify_witness=verify,
        known_reductions=["3-Coloring is NP-complete"],
    )
    default_registry.register(spec)


_register()


class GraphColoringProblem:
    identity = GRAPH_COLORING_IDENTITY
