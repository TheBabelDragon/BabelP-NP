"""Independent verification of SAT results and witnesses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence

from babelp_np.sat.formula import CNFFormula, evaluate_cnf, verify_sat_witness
from babelp_np.sat.solvers.base import SolverResult, SolverStatus


@dataclass
class VerificationReport:
    ok: bool
    message: str
    details: Dict[str, Any] = field(default_factory=dict)


def verify_assignment(formula: CNFFormula, assignment: Sequence[bool]) -> VerificationReport:
    """Independently verify a purported satisfying assignment."""
    if len(assignment) < formula.num_vars:
        return VerificationReport(
            ok=False,
            message=f"Assignment length {len(assignment)} < num_vars {formula.num_vars}",
        )
    try:
        sat = evaluate_cnf(formula, assignment)
    except Exception as e:
        return VerificationReport(ok=False, message=f"Evaluation error: {e}")
    if sat:
        return VerificationReport(
            ok=True,
            message="Assignment satisfies the formula",
            details={"num_vars": formula.num_vars, "num_clauses": len(formula)},
        )
    return VerificationReport(
        ok=False,
        message="Assignment does not satisfy the formula",
        details={"num_vars": formula.num_vars, "num_clauses": len(formula)},
    )


def verify_solver_result(
    formula: CNFFormula,
    result: SolverResult,
    reference: Optional[SolverResult] = None,
) -> VerificationReport:
    """Verify a solver result.

    - SAT: must supply a verifiable assignment.
    - UNSAT: if a reference solver is provided, statuses must agree;
      otherwise we can only record that no witness was claimed.
    """
    if result.status == SolverStatus.SAT:
        if result.assignment is None:
            return VerificationReport(
                ok=False,
                message="SAT claimed but no assignment provided",
            )
        rep = verify_assignment(formula, result.assignment)
        if not rep.ok:
            return VerificationReport(
                ok=False,
                message=f"SAT witness failed verification: {rep.message}",
                details=rep.details,
            )
        return VerificationReport(
            ok=True,
            message="SAT witness independently verified",
            details={"solver_id": result.solver_id, **rep.details},
        )

    if result.status == SolverStatus.UNSAT:
        if reference is not None:
            if reference.status != SolverStatus.UNSAT:
                return VerificationReport(
                    ok=False,
                    message=f"UNSAT claimed but reference returned {reference.status.value}",
                    details={
                        "solver_id": result.solver_id,
                        "reference_id": reference.solver_id,
                    },
                )
            return VerificationReport(
                ok=True,
                message="UNSAT agrees with independent reference solver",
                details={
                    "solver_id": result.solver_id,
                    "reference_id": reference.solver_id,
                },
            )
        return VerificationReport(
            ok=True,
            message="UNSAT claimed (no independent certificate; reference not supplied)",
            details={"solver_id": result.solver_id, "certificate": False},
        )

    return VerificationReport(
        ok=False,
        message=f"Cannot verify status {result.status.value}",
        details={"solver_id": result.solver_id},
    )
