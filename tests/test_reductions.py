"""Tests for reductions."""

from babelp_np.sat.formula import CNFFormula, Literal
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.reductions import three_sat_to_sat, sat_to_three_sat, compose
from babelp_np.sat.solvers.base import SolverStatus


def test_three_sat_to_sat_identity():
    f = CNFFormula(2)
    f.add_clause(Literal(1, True), Literal(2, False), Literal(1, False))
    result = three_sat_to_sat.apply(f)
    assert result.instance.num_vars == 2
    assert len(result.instance.clauses) == 1


def test_sat_to_three_sat_preserves_sat():
    # Long clause
    f = CNFFormula(4)
    f.add_clause(
        Literal(1, True),
        Literal(2, True),
        Literal(3, True),
        Literal(4, True),
    )
    result = sat_to_three_sat.apply(f)
    assert result.instance.num_vars >= 4
    # All clauses length ≤ 3
    for cl in result.instance.clauses:
        assert len(cl) <= 3

    bf = BruteForceSolver(max_vars=20)
    orig = bf.solve(f)
    reduced = bf.solve(result.instance)
    assert orig.status == reduced.status


def test_sat_to_three_sat_preserves_unsat():
    f = CNFFormula(2)
    f.add_clause(Literal(1, True), Literal(2, True), Literal(1, False), Literal(2, False))
    f.add_clause(Literal(1, False))
    f.add_clause(Literal(1, True))
    # This is UNSAT (x1 and ¬x1)
    result = sat_to_three_sat.apply(f)
    bf = BruteForceSolver(max_vars=15)
    assert bf.solve(f).status == SolverStatus.UNSAT
    assert bf.solve(result.instance).status == SolverStatus.UNSAT


def test_compose():
    f = CNFFormula(2)
    f.add_clause(Literal(1, True), Literal(2, True))
    r = compose(three_sat_to_sat, sat_to_three_sat)
    # 3SAT→SAT→3SAT
    out = r.apply(f)
    assert out.instance.num_vars >= 2
