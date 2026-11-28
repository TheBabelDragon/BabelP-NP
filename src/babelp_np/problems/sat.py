"""SAT and 3-SAT problem definitions."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .registry import (
    ComplexityClass,
    ProblemIdentity,
    ProblemSpec,
    default_registry,
)


@dataclass(frozen=True)
class Literal:
    """A literal: variable index (1-based) and polarity."""

    var: int  # 1-based variable index
    positive: bool = True

    def __neg__(self) -> "Literal":
        return Literal(self.var, not self.positive)

    def __str__(self) -> str:
        return str(self.var) if self.positive else f"-{self.var}"

    def __repr__(self) -> str:
        return f"Literal({self.var}, {self.positive})"


@dataclass
class Clause:
    """A disjunction of literals."""

    literals: List[Literal] = field(default_factory=list)

    def __iter__(self):
        return iter(self.literals)

    def __len__(self) -> int:
        return len(self.literals)

    def is_unit(self) -> bool:
        return len(self.literals) == 1

    def is_empty(self) -> bool:
        return len(self.literals) == 0


@dataclass
class CNFFormula:
    """Conjunctive Normal Form formula."""

    num_vars: int
    clauses: List[Clause] = field(default_factory=list)

    def __len__(self) -> int:
        return len(self.clauses)

    def add_clause(self, *lits: Literal) -> None:
        self.clauses.append(Clause(list(lits)))

    def is_empty(self) -> bool:
        return len(self.clauses) == 0

    def copy(self) -> "CNFFormula":
        return CNFFormula(
            self.num_vars,
            [Clause(list(c.literals)) for c in self.clauses],
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "num_vars": self.num_vars,
            "clauses": [
                [{"var": lit.var, "positive": lit.positive} for lit in c.literals]
                for c in self.clauses
            ],
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "CNFFormula":
        f = cls(d["num_vars"])
        for cl in d["clauses"]:
            f.clauses.append(
                Clause([Literal(item["var"], item["positive"]) for item in cl])
            )
        return f


def evaluate_cnf(formula: CNFFormula, assignment: Sequence[bool]) -> bool:
    """Evaluate CNF under a complete assignment (0-based or 1-based handled)."""
    # assignment[i] is value of variable i+1 (True = positive)
    if len(assignment) < formula.num_vars:
        raise ValueError("Incomplete assignment")
    for clause in formula.clauses:
        satisfied = False
        for lit in clause.literals:
            val = assignment[lit.var - 1]
            if (lit.positive and val) or (not lit.positive and not val):
                satisfied = True
                break
        if not satisfied:
            return False
    return True


def verify_sat_witness(formula: CNFFormula, assignment: Sequence[bool]) -> bool:
    """Independent verification of a satisfying assignment."""
    try:
        return evaluate_cnf(formula, assignment)
    except Exception:
        return False


def serialize_cnf(formula: CNFFormula) -> str:
    return json.dumps(formula.to_dict(), sort_keys=True)


def deserialize_cnf(s: str) -> CNFFormula:
    return CNFFormula.from_dict(json.loads(s))


# --- Problem registration ---

SAT_IDENTITY = ProblemIdentity(
    name="SAT",
    version="0.1.0",
    description="Boolean satisfiability: does there exist an assignment making the CNF true?",
    complexity=ComplexityClass.NP_COMPLETE,
    source_reference="Cook–Levin theorem (1971)",
)

THREE_SAT_IDENTITY = ProblemIdentity(
    name="3-SAT",
    version="0.1.0",
    description="SAT restricted to clauses of length at most 3.",
    complexity=ComplexityClass.NP_COMPLETE,
    source_reference="Karp (1972)",
)


def _register_sat() -> None:
    sat_spec = ProblemSpec(
        identity=SAT_IDENTITY,
        input_schema={
            "type": "object",
            "properties": {
                "num_vars": {"type": "integer", "minimum": 0},
                "clauses": {
                    "type": "array",
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "var": {"type": "integer"},
                                "positive": {"type": "boolean"},
                            },
                        },
                    },
                },
            },
        },
        witness_schema={
            "type": "array",
            "items": {"type": "boolean"},
            "description": "Assignment of length num_vars",
        },
        decision_semantics="YES iff there exists a satisfying assignment",
        serialize_instance=serialize_cnf,
        deserialize_instance=deserialize_cnf,
        verify_witness=verify_sat_witness,
        known_reductions=["3-SAT → SAT (trivial)", "SAT → 3-SAT (standard)"],
        metadata={"decision": True},
    )
    default_registry.register(sat_spec)

    three_sat_spec = ProblemSpec(
        identity=THREE_SAT_IDENTITY,
        input_schema=sat_spec.input_schema,
        witness_schema=sat_spec.witness_schema,
        decision_semantics="YES iff there exists a satisfying assignment (clauses ≤ 3)",
        serialize_instance=serialize_cnf,
        deserialize_instance=deserialize_cnf,
        verify_witness=verify_sat_witness,
        known_reductions=["3-SAT is NP-complete (Karp)"],
        metadata={"decision": True, "clause_bound": 3},
    )
    default_registry.register(three_sat_spec)


_register_sat()


class SATProblem:
    """Convenience wrapper."""

    identity = SAT_IDENTITY

    @staticmethod
    def create(num_vars: int, clauses: List[List[Tuple[int, bool]]]) -> CNFFormula:
        f = CNFFormula(num_vars)
        for cl in clauses:
            f.add_clause(*[Literal(v, p) for v, p in cl])
        return f


class ThreeSATProblem:
    identity = THREE_SAT_IDENTITY
