"""Subset Sum decision problem."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Sequence

from .registry import ComplexityClass, ProblemIdentity, ProblemSpec, default_registry


def verify_subset_sum(numbers: Sequence[int], target: int, subset_indices: Sequence[int]) -> bool:
    s = 0
    seen = set()
    for i in subset_indices:
        if i < 0 or i >= len(numbers) or i in seen:
            return False
        seen.add(i)
        s += numbers[i]
    return s == target


SUBSET_SUM_IDENTITY = ProblemIdentity(
    name="SubsetSum",
    version="0.1.0",
    description="Does a multiset of integers contain a subset summing to target?",
    complexity=ComplexityClass.NP_COMPLETE,
    source_reference="Karp (1972)",
)


def _register() -> None:
    def serialize(inst: Dict[str, Any]) -> str:
        return json.dumps(inst, sort_keys=True)

    def deserialize(s: str) -> Dict[str, Any]:
        return json.loads(s)

    def verify(inst: Dict[str, Any], witness: Sequence[int]) -> bool:
        return verify_subset_sum(inst["numbers"], inst["target"], witness)

    spec = ProblemSpec(
        identity=SUBSET_SUM_IDENTITY,
        input_schema={
            "type": "object",
            "properties": {
                "numbers": {"type": "array", "items": {"type": "integer"}},
                "target": {"type": "integer"},
            },
        },
        witness_schema={"type": "array", "items": {"type": "integer"}},
        decision_semantics="YES iff there is a subset summing to target",
        serialize_instance=serialize,
        deserialize_instance=deserialize,
        verify_witness=verify,
        known_reductions=["Subset Sum is NP-complete"],
    )
    default_registry.register(spec)


_register()


class SubsetSumProblem:
    identity = SUBSET_SUM_IDENTITY
