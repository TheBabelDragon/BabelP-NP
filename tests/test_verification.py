"""Regression tests for verification semantics."""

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
from babelp_np.observatory.metrics import measure_solver_run
from babelp_np.foundry.generators import random_k_sat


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
    rep = verify_assignment(f, [False, False])
    assert not rep.ok
    assert rep.level == VerificationLevel.UNVERIFIED


def test_sat_missing_witness():
    f = _sat_formula()
    result = SolverResult(status=SolverStatus.SAT, assignment=None, solver_id="test")
    rep = verify_solver_result(f, result)
    assert not rep.ok
    assert "no assignment" in rep.message.lower()


def test_sat_assignment_too_short():
    f = _sat_formula()
    rep = verify_assignment(f, [True])  # length 1 < 2
    assert not rep.ok
    assert "!=" in rep.message or "length" in rep.message.lower()
    assert rep.details.get("expected_length") == 2
    assert rep.details.get("actual_length") == 1


def test_sat_assignment_too_long():
    f = _sat_formula()
    rep = verify_assignment(f, [True, False, True])  # length 3 > 2
    assert not rep.ok
    assert "!=" in rep.message or "length" in rep.message.lower()
    assert rep.details.get("expected_length") == 2
    assert rep.details.get("actual_length") == 3


def test_sat_malformed_type():
    f = _sat_formula()
    rep = verify_assignment(f, [1, 0])  # ints, not bools
    assert not rep.ok
    assert "not bool" in rep.message.lower()


def test_malformed_never_reaches_evaluation():
    """Oversized / short / non-bool assignments are rejected before evaluate_cnf."""
    f = _sat_formula()
    # If evaluation were reached with wrong length, evaluate_cnf would raise
    # or silently use a slice. We assert structural rejection instead.
    for bad in ([True], [True, False, True], ["a", "b"], [1, 0]):
        rep = verify_assignment(f, bad)
        assert not rep.ok
        assert rep.method == "witness_check"
        assert "Evaluation error" not in rep.message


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
    rep = verify_solver_result(f, result)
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
    assert rep.level != VerificationLevel.VERIFIED


def test_cross_check_disagreement():
    f = _sat_formula()
    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT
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


def test_experiment_record_preserves_verification_levels():
    """Exported experiment records keep verified / cross_checked / unverified distinct."""
    # SAT → verified
    f_sat, _ = random_k_sat(4, 6, seed=1)
    dpll = DPLLSolver()
    rec_sat = measure_solver_run(dpll, f_sat, "lvl-sat", seed=1)
    if rec_sat.result_status == "SAT":
        assert rec_sat.verification["level"] == "verified"
        assert rec_sat.verification["ok"] is True

    # UNSAT without proof → unverified
    f_unsat = _unsat_formula()
    rec_unsat = measure_solver_run(dpll, f_unsat, "lvl-unsat", seed=0)
    assert rec_unsat.result_status == "UNSAT"
    assert rec_unsat.verification["level"] == "unverified"
    assert rec_unsat.verification["ok"] is False

    # UNSAT with reference → cross_checked
    bf = BruteForceSolver()
    ref = bf.solve(f_unsat)
    rec_cc = measure_solver_run(
        dpll, f_unsat, "lvl-cc", seed=0, reference_result=ref
    )
    assert rec_cc.result_status == "UNSAT"
    assert rec_cc.verification["level"] == "cross_checked"
    assert rec_cc.verification["ok"] is True
    assert rec_cc.verification["level"] != "verified"
