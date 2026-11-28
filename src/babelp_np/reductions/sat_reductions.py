"""SAT-family reductions."""

from __future__ import annotations

from typing import Any, Dict, List

from babelp_np.sat.formula import CNFFormula, Literal, Clause
from .base import Reduction, ReductionResult


def _three_sat_to_sat_transform(formula: CNFFormula) -> ReductionResult[CNFFormula]:
    """Identity embedding: 3-SAT is already SAT."""
    # Resource accounting: linear in size
    size = formula.num_vars + sum(len(c) for c in formula.clauses)
    return ReductionResult(
        instance=formula.copy(),
        resource_account={
            "ops": size,
            "new_vars": 0,
            "new_clauses": 0,
            "poly_degree_claim": 1,
        },
        provenance={"note": "trivial embedding"},
    )


three_sat_to_sat = Reduction(
    source_id="3-SAT@0.1.0",
    dest_id="SAT@0.1.0",
    name="3SAT→SAT",
    version="0.1.0",
    transform=_three_sat_to_sat_transform,
    description="Trivial embedding of 3-SAT into SAT",
    poly_time_claim="O(n + m) — identity",
)


def _sat_to_three_sat_transform(formula: CNFFormula) -> ReductionResult[CNFFormula]:
    """Standard reduction from SAT to 3-SAT by splitting long clauses.

    For a clause (l1 ∨ l2 ∨ … ∨ lk) with k > 3, introduce fresh variables
    y1 … y_{k-3} and produce:
      (l1 ∨ l2 ∨ y1)
      (¬y1 ∨ l3 ∨ y2)
      …
      (¬y_{k-3} ∨ l_{k-1} ∨ lk)
    """
    new_vars = formula.num_vars
    new_clauses: List[Clause] = []
    ops = 0

    for clause in formula.clauses:
        lits = list(clause.literals)
        ops += len(lits)
        if len(lits) <= 3:
            new_clauses.append(Clause(list(lits)))
            continue
        # Split
        # First: l1 ∨ l2 ∨ y1
        y = new_vars + 1
        new_vars += 1
        new_clauses.append(
            Clause([lits[0], lits[1], Literal(y, True)])
        )
        for i in range(2, len(lits) - 2):
            y_next = new_vars + 1
            new_vars += 1
            new_clauses.append(
                Clause([
                    Literal(y, False),
                    lits[i],
                    Literal(y_next, True),
                ])
            )
            y = y_next
            ops += 3
        # Last: ¬y ∨ l_{k-1} ∨ lk
        new_clauses.append(
            Clause([
                Literal(y, False),
                lits[-2],
                lits[-1],
            ])
        )
        ops += 3

    result_formula = CNFFormula(new_vars, new_clauses)
    return ReductionResult(
        instance=result_formula,
        resource_account={
            "ops": ops,
            "new_vars": new_vars - formula.num_vars,
            "new_clauses": len(new_clauses) - len(formula.clauses),
            "poly_degree_claim": 1,
        },
        provenance={"method": "clause splitting"},
    )


sat_to_three_sat = Reduction(
    source_id="SAT@0.1.0",
    dest_id="3-SAT@0.1.0",
    name="SAT→3SAT",
    version="0.1.0",
    transform=_sat_to_three_sat_transform,
    description="Standard linear-size reduction from SAT to 3-SAT via auxiliary variables",
    poly_time_claim="O(n + m) — linear in original size",
)
