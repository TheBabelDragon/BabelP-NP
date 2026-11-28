"""Formal problem registry with identities, schemas, and metadata."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Protocol, Type


class ComplexityClass(str, Enum):
    P = "P"
    NP = "NP"
    NP_COMPLETE = "NP-Complete"
    NP_HARD = "NP-Hard"
    CO_NP = "co-NP"
    UNKNOWN = "Unknown"


@dataclass(frozen=True)
class ProblemIdentity:
    """Formal identity of a decision problem."""

    name: str
    version: str
    description: str
    complexity: ComplexityClass
    source_reference: str = ""  # provenance of classification


@dataclass
class ProblemSpec:
    """Complete specification of a registered problem."""

    identity: ProblemIdentity
    input_schema: Dict[str, Any]
    witness_schema: Dict[str, Any]
    decision_semantics: str
    serialize_instance: Callable[[Any], str]
    deserialize_instance: Callable[[str], Any]
    verify_witness: Callable[[Any, Any], bool]
    known_reductions: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


class ProblemRegistry:
    """Central registry of decision problems."""

    def __init__(self) -> None:
        self._problems: Dict[str, ProblemSpec] = {}

    def register(self, spec: ProblemSpec) -> None:
        key = f"{spec.identity.name}@{spec.identity.version}"
        if key in self._problems:
            raise ValueError(f"Problem already registered: {key}")
        self._problems[key] = spec

    def get(self, name: str, version: str = "0.1.0") -> ProblemSpec:
        key = f"{name}@{version}"
        if key not in self._problems:
            raise KeyError(f"Unknown problem: {key}")
        return self._problems[key]

    def list_problems(self) -> List[str]:
        return sorted(self._problems.keys())

    def has(self, name: str, version: str = "0.1.0") -> bool:
        return f"{name}@{version}" in self._problems


# Global default registry
default_registry = ProblemRegistry()
