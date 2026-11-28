"""Independent verification engine."""

from .verifier import (
    verify_assignment,
    verify_solver_result,
    VerificationReport,
)

__all__ = ["verify_assignment", "verify_solver_result", "VerificationReport"]
