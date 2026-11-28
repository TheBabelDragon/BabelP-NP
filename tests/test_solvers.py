"""Tests for brute-force and DPLL solvers."""

import pytest
from babelp_np.sat.formula import CNFFormula, Literal
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.sat.solvers.dpll import DPLLSolver, VarSelect
from babelp_np.sat.solvers.base import SolverStatus
from babelp_np.verification.verifier import verify_assignment, verify_solver_result


def make_sat_formula():
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, True))
    f.add_clause(Literal(1, False), Literal(3, True))
    f.add_clause(Literal(2, False), Literal(3, False))
    return f


def make_unsat_formula():
    f = CNFFormula(1)
    f.add_clause(Literal(1, True))
    f.add_clause(Literal(1, False))
    return f


def test_brute_force_sat():
    bf = BruteForceSolver()
    f = make_sat_formula()
    r = bf.solve(f)
    assert r.status == SolverStatus.SAT
    assert r.assignment is not None
    assert verify_assignment(f, r.assignment).ok


def test_brute_force_unsat():
    bf = BruteForceSolver()
    f = make_unsat_formula()
    r = bf.solve(f)
    assert r.status == SolverStatus.UNSAT


def test_dpll_sat():
    dpll = DPLLSolver(var_select=VarSelect.FIRST)
    f = make_sat_formula()
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT
    assert verify_assignment(f, r.assignment).ok


def test_dpll_unsat():
    dpll = DPLLSolver()
    f = make_unsat_formula()
    r = dpll.solve(f)
    assert r.status == SolverStatus.UNSAT


def test_dpll_agrees_with_brute():
    bf = BruteForceSolver()
    dpll = DPLLSolver(var_select=VarSelect.DLIS)
    for n in range(1, 6):
        f = CNFFormula(n)
        # empty formula is SAT
        rb = bf.solve(f)
        rd = dpll.solve(f)
        assert rb.status == rd.status == SolverStatus.SAT

    f = make_unsat_formula()
    assert bf.solve(f).status == dpll.solve(f).status == SolverStatus.UNSAT


def test_dpll_strategies_deterministic():
    f = make_sat_formula()
    for strat in [VarSelect.FIRST, VarSelect.DLIS, VarSelect.JW]:
        s = DPLLSolver(var_select=strat)
        r1 = s.solve(f, seed=0)
        r2 = s.solve(f, seed=0)
        assert r1.status == r2.status
        assert r1.stats["nodes"] == r2.stats["nodes"]


def test_verify_solver_result():
    bf = BruteForceSolver()
    dpll = DPLLSolver()
    f = make_sat_formula()
    ref = bf.solve(f)
    res = dpll.solve(f)
    report = verify_solver_result(f, res, reference=ref)
    assert report.ok
