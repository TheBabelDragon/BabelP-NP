"""Regression tests for verification semantics."""

import pytest
from babelp_np.sat.formula import CNFFormula, Literal
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.sat.solvers.dpll import DPLLSolver
from babelp_np.sat.solvers.base import SolverResult, SolverStatus
from babelp_np.verification.verifier import (
    verify_assignment,
    verify_solver_result,
    exhaustive_unsat_check,
    VerificationLevel,
    EXHAUSTIVE_UNSAT_VAR_LIMIT,
)


def _sat_formula():
    f = CNFFormula(2)
    f.add_clause(Literal(1, True), Literal(2, True))
    return f


def _unsat_formula():
    f = CNFFormula(1)
    f.add_clause(Literal(1, True))
    f.add_clause(Literal(1, False))
    return f


def test_sat_valid_witness():
    f = _sat_formula()
    rep = verify_assignment(f, [True, False])
    assert rep.ok
    assert rep.level == VerificationLevel.VERIFIED
    assert rep.method == "witness_check"


def test_sat_invalid_witness():
    f = _sat_formula()
    # Both false does not satisfy (x1 ∨ x2)
    rep = verify_assignment(f, [False, False])
    assert not rep.ok
    assert rep.level == VerificationLevel.UNVERIFIED


def test_sat_missing_witness():
    f = _sat_formula()
    result = SolverResult(status=SolverStatus.SAT, assignment=None, solver_id="test")
    rep = verify_solver_result(f, result)
    assert not rep.ok
    assert "no assignment" in rep.message.lower()


def test_sat_malformed_length():
    f = _sat_formula()
    rep = verify_assignment(f, [True])  # too short
    assert not rep.ok


def test_sat_malformed_type():
    f = _sat_formula()
    rep = verify_assignment(f, [1, 0])  # ints, not bools
    assert not rep.ok
    assert "not bool" in rep.message.lower()


def test_unsat_exhaustive_proof():
    f = _unsat_formula()
    rep = exhaustive_unsat_check(f)
    assert rep.ok
    assert rep.level == VerificationLevel.VERIFIED
    assert rep.method == "exhaustive"

    result = SolverResult(status=SolverStatus.UNSAT, solver_id="dpll")
    rep2 = verify_solver_result(f, result, exhaustive_unsat=True)
    assert rep2.ok
    assert rep2.level == VerificationLevel.VERIFIED
    assert rep2.method == "exhaustive"


def test_unsat_without_certificate_is_unverified():
    """Unsupported UNSAT claim must NOT produce ok=True."""
    f = _unsat_formula()
    result = SolverResult(status=SolverStatus.UNSAT, solver_id="dpll")
    rep = verify_solver_result(f, result)  # no reference, no exhaustive
    assert not rep.ok, "UNSAT without proof must not be ok=True"
    assert rep.level == VerificationLevel.UNVERIFIED
    assert rep.method == "none"


def test_unsat_above_exhaustive_limit():
    f = CNFFormula(EXHAUSTIVE_UNSAT_VAR_LIMIT + 1)
    f.add_clause(Literal(1, True))
    f.add_clause(Literal(1, False))
    rep = exhaustive_unsat_check(f)
    assert not rep.ok
    assert rep.level == VerificationLevel.UNVERIFIED
    assert "exceeds" in rep.message.lower() or "limit" in rep.message.lower()

    result = SolverResult(status=SolverStatus.UNSAT, solver_id="dpll")
    rep2 = verify_solver_result(f, result, exhaustive_unsat=True)
    # Still unverified (limit exceeded, no reference)
    assert not rep2.ok or rep2.level != VerificationLevel.VERIFIED


def test_cross_check_agreement():
    f = _unsat_formula()
    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.UNSAT
    result = SolverResult(status=SolverStatus.UNSAT, solver_id="dpll")
    rep = verify_solver_result(f, result, reference=ref)
    assert rep.ok
    assert rep.level == VerificationLevel.CROSS_CHECKED
    assert rep.method == "cross_check"
    # Cross-check is NOT the same as verified
    assert rep.level != VerificationLevel.VERIFIED


def test_cross_check_disagreement():
    f = _sat_formula()
    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT
    # Solver falsely claims UNSAT
    result = SolverResult(status=SolverStatus.UNSAT, solver_id="bad")
    rep = verify_solver_result(f, result, reference=ref)
    assert not rep.ok
    assert rep.level == VerificationLevel.UNVERIFIED


def test_sat_solver_result_verified():
    f = _sat_formula()
    dpll = DPLLSolver()
    res = dpll.solve(f)
    rep = verify_solver_result(f, res)
    assert rep.ok
    assert rep.level == VerificationLevel.VERIFIED
    assert rep.method == "witness_check"
