"""Brute-force reference SAT solver for bounded instances."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from babelp_np.sat.formula import CNFFormula, evaluate_cnf
from .base import BaseSolver, SolverResult, SolverStatus


class BruteForceSolver(BaseSolver):
    """Exhaustive enumeration of all 2^n assignments.

    Intended only for small instances (n ≤ ~20 recommended).
    Provides an independent reference for correctness checks.
    """

    solver_id = "brute-force"
    solver_version = "0.1.0"

    def __init__(self, max_vars: int = 22) -> None:
        self.max_vars = max_vars

    def get_config(self) -> Dict[str, Any]:
        return {"max_vars": self.max_vars}

    def solve(
        self,
        formula: CNFFormula,
        seed: Optional[int] = None,
        **kwargs: Any,
    ) -> SolverResult:
        n = formula.num_vars
        if n > self.max_vars:
            return SolverResult(
                status=SolverStatus.ERROR,
                stats={"error": f"Too many variables ({n} > {self.max_vars})"},
                solver_id=self.solver_id,
                solver_version=self.solver_version,
                config=self.get_config(),
                seed=seed,
            )

        nodes = 0
        for i in range(1 << n):
            nodes += 1
            assignment = [(i >> j) & 1 == 1 for j in range(n)]
            if evaluate_cnf(formula, assignment):
                return SolverResult(
                    status=SolverStatus.SAT,
                    assignment=assignment,
                    stats={
                        "nodes": nodes,
                        "decisions": nodes,
                        "propagations": 0,
                        "conflicts": 0,
                    },
                    solver_id=self.solver_id,
                    solver_version=self.solver_version,
                    config=self.get_config(),
                    seed=seed,
                )

        return SolverResult(
            status=SolverStatus.UNSAT,
            stats={
                "nodes": nodes,
                "decisions": nodes,
                "propagations": 0,
                "conflicts": 0,
            },
            solver_id=self.solver_id,
            solver_version=self.solver_version,
            config=self.get_config(),
            seed=seed,
        )
