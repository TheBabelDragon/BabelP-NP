"""Independent verification of SAT results and witnesses.

Distinguishes clearly among:
  - verified       (SAT witness validated, or UNSAT established by exhaustive enumeration)
  - cross_checked  (independent solver agrees; not a mathematical certificate)
  - unverified     (claim recorded but not independently established)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence

from babelp_np.sat.formula import CNFFormula, evaluate_cnf
from babelp_np.sat.solvers.base import SolverResult, SolverStatus

# Hard limit for exhaustive UNSAT verification to avoid accidental exponential work.
EXHAUSTIVE_UNSAT_VAR_LIMIT = 16


class VerificationLevel(str, Enum):
    VERIFIED = "verified"
    CROSS_CHECKED = "cross_checked"
    UNVERIFIED = "unverified"


@dataclass
class VerificationReport:
    ok: bool
    message: str
    level: VerificationLevel = VerificationLevel.UNVERIFIED
    method: str = "none"
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "message": self.message,
            "level": self.level.value,
            "method": self.method,
            **self.details,
        }


def verify_assignment(
    formula: CNFFormula, assignment: Sequence[Any]
) -> VerificationReport:
    """Independently verify a purported satisfying assignment."""
    if not isinstance(assignment, (list, tuple)):
        return VerificationReport(
            ok=False,
            message=f"Assignment must be a sequence, got {type(assignment).__name__}",
            level=VerificationLevel.UNVERIFIED,
            method="witness_check",
        )
    if len(assignment) < formula.num_vars:
        return VerificationReport(
            ok=False,
            message=f"Assignment length {len(assignment)} < num_vars {formula.num_vars}",
            level=VerificationLevel.UNVERIFIED,
            method="witness_check",
        )
    # Reject non-boolean values
    for i, v in enumerate(assignment[: formula.num_vars]):
        if not isinstance(v, bool):
            return VerificationReport(
                ok=False,
                message=f"Assignment value at index {i} is not bool: {type(v).__name__}",
                level=VerificationLevel.UNVERIFIED,
                method="witness_check",
            )
    try:
        sat = evaluate_cnf(formula, list(assignment[: formula.num_vars]))
    except Exception as e:
        return VerificationReport(
            ok=False,
            message=f"Evaluation error: {e}",
            level=VerificationLevel.UNVERIFIED,
            method="witness_check",
        )
    if sat:
        return VerificationReport(
            ok=True,
            message="Assignment satisfies the formula",
            level=VerificationLevel.VERIFIED,
            method="witness_check",
            details={"num_vars": formula.num_vars, "num_clauses": len(formula)},
        )
    return VerificationReport(
        ok=False,
        message="Assignment does not satisfy the formula",
        level=VerificationLevel.UNVERIFIED,
        method="witness_check",
        details={"num_vars": formula.num_vars, "num_clauses": len(formula)},
    )


def exhaustive_unsat_check(
    formula: CNFFormula,
    max_vars: int = EXHAUSTIVE_UNSAT_VAR_LIMIT,
) -> VerificationReport:
    """Enumerate all assignments up to max_vars and confirm none satisfy.

    Returns ok=True / level=verified only when the formula is proven unsatisfiable
    by exhaustive search within the variable limit.
    """
    n = formula.num_vars
    if n > max_vars:
        return VerificationReport(
            ok=False,
            message=(
                f"Exhaustive UNSAT verification refused: num_vars={n} exceeds "
                f"limit={max_vars}"
            ),
            level=VerificationLevel.UNVERIFIED,
            method="exhaustive",
            details={"num_vars": n, "limit": max_vars},
        )
    if n == 0:
        # Empty formula (no clauses) is SAT; empty with empty clauses is SAT.
        # If there are empty clauses, UNSAT.
        has_empty = any(len(c) == 0 for c in formula.clauses)
        if has_empty:
            return VerificationReport(
                ok=True,
                message="Empty clause present — UNSAT by inspection",
                level=VerificationLevel.VERIFIED,
                method="exhaustive",
                details={"num_vars": 0},
            )
        return VerificationReport(
            ok=False,
            message="Empty formula is satisfiable",
            level=VerificationLevel.UNVERIFIED,
            method="exhaustive",
            details={"num_vars": 0},
        )

    for i in range(1 << n):
        assignment = [(i >> j) & 1 == 1 for j in range(n)]
        if evaluate_cnf(formula, assignment):
            return VerificationReport(
                ok=False,
                message="Exhaustive search found a satisfying assignment — not UNSAT",
                level=VerificationLevel.UNVERIFIED,
                method="exhaustive",
                details={"num_vars": n, "found_sat": True},
            )
    return VerificationReport(
        ok=True,
        message=f"Exhaustive enumeration of 2^{n} assignments found none satisfying",
        level=VerificationLevel.VERIFIED,
        method="exhaustive",
        details={"num_vars": n, "assignments_checked": 1 << n},
    )


def verify_solver_result(
    formula: CNFFormula,
    result: SolverResult,
    reference: Optional[SolverResult] = None,
    *,
    exhaustive_unsat: bool = False,
    exhaustive_var_limit: int = EXHAUSTIVE_UNSAT_VAR_LIMIT,
) -> VerificationReport:
    """Verify a solver result with strict semantics.

    SAT
      Require a satisfying assignment; validate against the formula.
      ok=True only after successful witness validation (level=verified).

    UNSAT
      Never treat the mere claim of UNSAT as proof.
      - If exhaustive_unsat=True and n ≤ limit: run exhaustive check.
      - If a reference solver agrees: record cross_checked (ok=True only for
        the cross-check agreement path when exhaustive is not requested;
        level remains cross_checked, not verified).
      - Otherwise: unverified (ok=False).

    An independent solver's agreement is a cross-check, not a mathematical
    certificate by itself.
    """
    if result.status == SolverStatus.SAT:
        if result.assignment is None:
            return VerificationReport(
                ok=False,
                message="SAT claimed but no assignment provided",
                level=VerificationLevel.UNVERIFIED,
                method="witness_check",
                details={"solver_id": result.solver_id},
            )
        rep = verify_assignment(formula, result.assignment)
        if not rep.ok:
            return VerificationReport(
                ok=False,
                message=f"SAT witness failed verification: {rep.message}",
                level=VerificationLevel.UNVERIFIED,
                method="witness_check",
                details={"solver_id": result.solver_id, **rep.details},
            )
        return VerificationReport(
            ok=True,
            message="SAT witness independently verified",
            level=VerificationLevel.VERIFIED,
            method="witness_check",
            details={"solver_id": result.solver_id, **rep.details},
        )

    if result.status == SolverStatus.UNSAT:
        # Optional exhaustive proof path
        if exhaustive_unsat:
            exh = exhaustive_unsat_check(formula, max_vars=exhaustive_var_limit)
            if exh.ok and exh.level == VerificationLevel.VERIFIED:
                return VerificationReport(
                    ok=True,
                    message=exh.message,
                    level=VerificationLevel.VERIFIED,
                    method="exhaustive",
                    details={
                        "solver_id": result.solver_id,
                        **exh.details,
                    },
                )
            # Exhaustive refused or found SAT — fall through to other paths
            if not exh.ok and exh.details.get("found_sat"):
                return VerificationReport(
                    ok=False,
                    message=(
                        "UNSAT claimed but exhaustive search found a satisfying "
                        "assignment"
                    ),
                    level=VerificationLevel.UNVERIFIED,
                    method="exhaustive",
                    details={"solver_id": result.solver_id, **exh.details},
                )
            # Limit exceeded
            if formula.num_vars > exhaustive_var_limit:
                # Still allow cross-check recording below
                pass

        # Cross-check against reference solver
        if reference is not None:
            if reference.status != SolverStatus.UNSAT:
                return VerificationReport(
                    ok=False,
                    message=(
                        f"UNSAT claimed but reference returned {reference.status.value}"
                    ),
                    level=VerificationLevel.UNVERIFIED,
                    method="cross_check",
                    details={
                        "solver_id": result.solver_id,
                        "reference_id": reference.solver_id,
                        "reference_status": reference.status.value,
                    },
                )
            # Agreement is a cross-check, not a formal certificate
            return VerificationReport(
                ok=True,
                message="UNSAT agrees with independent reference solver (cross-check only)",
                level=VerificationLevel.CROSS_CHECKED,
                method="cross_check",
                details={
                    "solver_id": result.solver_id,
                    "reference_id": reference.solver_id,
                },
            )

        # No certificate, no exhaustive proof, no reference → unverified
        return VerificationReport(
            ok=False,
            message=(
                "UNSAT claimed without independent certificate or exhaustive "
                "verification"
            ),
            level=VerificationLevel.UNVERIFIED,
            method="none",
            details={
                "solver_id": result.solver_id,
                "certificate": False,
                "exhaustive_available": formula.num_vars
                <= exhaustive_var_limit,
            },
        )

    return VerificationReport(
        ok=False,
        message=f"Cannot verify status {result.status.value}",
        level=VerificationLevel.UNVERIFIED,
        method="none",
        details={"solver_id": result.solver_id},
    )
