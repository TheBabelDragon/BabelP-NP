"""Independent verification engine."""

from .verifier import (
    verify_assignment,
    verify_solver_result,
    exhaustive_unsat_check,
    VerificationReport,
    VerificationLevel,
    EXHAUSTIVE_UNSAT_VAR_LIMIT,
)

__all__ = [
    "verify_assignment",
    "verify_solver_result",
    "exhaustive_unsat_check",
    "VerificationReport",
    "VerificationLevel",
    "EXHAUSTIVE_UNSAT_VAR_LIMIT",
]
