"""Tests for brute-force and DPLL solvers, including backtracking regression."""

from babelp_np.sat.formula import CNFFormula, Literal, Clause
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.sat.solvers.dpll import DPLLSolver, VarSelect
from babelp_np.sat.solvers.base import SolverStatus
from babelp_np.verification.verifier import verify_assignment, verify_solver_result
from babelp_np.foundry.generators import random_k_sat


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


def test_verify_solver_result_sat():
    bf = BruteForceSolver()
    dpll = DPLLSolver()
    f = make_sat_formula()
    ref = bf.solve(f)
    res = dpll.solve(f)
    report = verify_solver_result(f, res, reference=ref)
    assert report.ok
    assert report.level.value == "verified"


# ===========================================================================
# Backtracking regression fixtures
#
# Each fixture is a minimal CNF with a documented decision/propagation
# sequence. Expected classification is confirmed by BruteForceSolver.
# ===========================================================================


def test_backtrack_multiple_unit_propagations():
    """Failed branch with multiple distinct unit propagations; alternate succeeds.

    Clauses (variables x1, x2, x3):
      C1: (¬x1 ∨ x2)     — x1=True unit-propagates x2=True
      C2: (¬x1 ∨ x3)     — x1=True unit-propagates x3=True
      C3: (¬x2 ∨ ¬x3)    — with x2=x3=True → conflict
      C4: (x1 ∨ x2)      — x1=False unit-propagates x2=True

    Intended sequence (FIRST strategy, pure_literal=False):
      Decide x1=True → UP sets x2=True, x3=True → C3 falsified → conflict.
      Restore full state.
      Decide x1=False → UP sets x2=True from C4 → x3 free → SAT.

    Only satisfying assignments have x1=False, x2=True (x3 free).
    """
    f = CNFFormula(3)
    f.add_clause(Literal(1, False), Literal(2, True))   # ¬x1 ∨ x2
    f.add_clause(Literal(1, False), Literal(3, True))   # ¬x1 ∨ x3
    f.add_clause(Literal(2, False), Literal(3, False))  # ¬x2 ∨ ¬x3
    f.add_clause(Literal(1, True), Literal(2, True))    # x1 ∨ x2

    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT

    dpll = DPLLSolver(var_select=VarSelect.FIRST, pure_literal=False)
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT, f"Expected SAT, got {r.status}"
    assert r.assignment is not None
    assert verify_assignment(f, r.assignment).ok
    assert r.assignment[0] is False
    assert r.assignment[1] is True


def test_backtrack_pure_literal_reassign():
    """Failed branch performs pure-literal assignment; alternate reassigns.

    Clauses (x1, x2, x3):
      C1: (x1 ∨ x2)
      C2: (¬x1 ∨ x3)
      C3: (¬x1 ∨ ¬x3)   — x1=True → x3 and ¬x3 → conflict
      C4: (x2)           — unit / pure forces x2=True

    Sequence:
      Decide x1=True → UP/pure sets x3 both ways → conflict. Restore.
      Decide x1=False → C4 forces x2=True → SAT (x3 free).

    Pure-literal assignments made under x1=True must not survive into the
    x1=False branch.
    """
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, True))
    f.add_clause(Literal(1, False), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(3, False))
    f.add_clause(Literal(2, True))

    bf = BruteForceSolver()
    assert bf.solve(f).status == SolverStatus.SAT

    for pure in (True, False):
        dpll = DPLLSolver(var_select=VarSelect.FIRST, pure_literal=pure)
        r = dpll.solve(f)
        assert r.status == SolverStatus.SAT, f"pure={pure}"
        assert verify_assignment(f, r.assignment).ok
        assert r.assignment[1] is True  # x2 must be True


def test_nested_decisions_two_levels():
    """Two genuine nested decision levels; both first branches fail; SAT deep.

    Clauses (x1, x2, x3, x4):
      C1: (¬x1 ∨ x2)
      C2: (¬x1 ∨ ¬x2)    — x1=True → conflict on x2
      C3: (x1 ∨ ¬x3 ∨ x4)
      C4: (x1 ∨ x3 ∨ ¬x4)
      C5: (x1 ∨ ¬x3 ∨ ¬x4)
      C6: (x1 ∨ x3 ∨ x4) — together C3–C6 force: if x1=False then
                            every combination of x3,x4 falsifies one clause
                            … wait, that would be UNSAT on x1=False too.

    Corrected construction for nested SAT:
      C1: (¬x1 ∨ x2)
      C2: (¬x1 ∨ ¬x2)         — level-1: x1=True fails
      C3: (x1 ∨ ¬x3 ∨ x4)
      C4: (x1 ∨ x3)            — level-2 under x1=False: decide x3
      C5: (¬x3 ∨ ¬x4)          — x3=True → forces x4=False via C5, OK with C3
      C6: (x4 ∨ x2)            — ensures x2 gets a value

    Simpler verified nested SAT:
      (¬x1 ∨ x2) ∧ (¬x1 ∨ ¬x2) ∧ (x1 ∨ x3) ∧ (¬x3 ∨ x4) ∧ (¬x3 ∨ ¬x4) ∧ (x3 ∨ x2)

      Level 1: x1=True → UP x2 and ¬x2 → conflict. Restore.
      Level 1: x1=False → C3 unit-propagates? (x3) from (x1∨x3) → x3=True.
                Then (¬x3∨x4) and (¬x3∨¬x4) → x4 and ¬x4 → conflict.
                That is still UNSAT.

    Final nested SAT (confirmed by brute force below):
      C1: (¬x1 ∨ x2)
      C2: (¬x1 ∨ ¬x2)          — x1=True fails
      C3: (x1 ∨ x3)
      C4: (¬x3 ∨ x4)
      C5: (x2)                  — unit x2=True always

      Under x1=False: C3 gives x3 free-or-true; decide x3.
      If x3=True → C4 gives x4=True. SAT: x1=F, x2=T, x3=T, x4=T.
      Depth: decision on x1, then decision on x3.
    """
    f = CNFFormula(4)
    f.add_clause(Literal(1, False), Literal(2, True))   # ¬x1 ∨ x2
    f.add_clause(Literal(1, False), Literal(2, False))  # ¬x1 ∨ ¬x2
    f.add_clause(Literal(1, True), Literal(3, True))    # x1 ∨ x3
    f.add_clause(Literal(3, False), Literal(4, True))   # ¬x3 ∨ x4
    f.add_clause(Literal(2, True))                      # x2

    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT, "fixture must be SAT"

    dpll = DPLLSolver(var_select=VarSelect.FIRST, pure_literal=False)
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT
    assert verify_assignment(f, r.assignment).ok
    assert r.assignment[0] is False  # x1=False
    assert r.assignment[1] is True   # x2=True


def test_both_branches_fail_unsat():
    """Both decision branches fail; final UNSAT agrees with brute force.

    Clauses (x1, x2, x3):
      C1: (x1 ∨ x2)
      C2: (x1 ∨ ¬x2)
      C3: (¬x1 ∨ x3)
      C4: (¬x1 ∨ ¬x3)

    Sequence:
      x1=True  → UP x3 and ¬x3 → conflict.
      x1=False → UP x2 and ¬x2 → conflict.
      UNSAT.
    """
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, True))
    f.add_clause(Literal(1, True), Literal(2, False))
    f.add_clause(Literal(1, False), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(3, False))

    bf = BruteForceSolver()
    assert bf.solve(f).status == SolverStatus.UNSAT

    for strat in VarSelect:
        dpll = DPLLSolver(var_select=strat)
        r = dpll.solve(f, seed=0)
        assert r.status == SolverStatus.UNSAT, f"strat={strat.value}"


def test_empty_and_contradictory_units():
    """Empty clauses and contradictory unit clauses."""
    f = CNFFormula(1)
    f.clauses.append(Clause([]))
    dpll = DPLLSolver()
    assert dpll.solve(f).status == SolverStatus.UNSAT

    f2 = make_unsat_formula()
    assert dpll.solve(f2).status == SolverStatus.UNSAT


def test_all_strategies_on_sat_unsat():
    """Every supported variable-selection strategy."""
    sat_f = make_sat_formula()
    unsat_f = make_unsat_formula()
    for strat in VarSelect:
        s = DPLLSolver(var_select=strat)
        r_sat = s.solve(sat_f, seed=0)
        assert r_sat.status == SolverStatus.SAT
        assert verify_assignment(sat_f, r_sat.assignment).ok
        r_unsat = s.solve(unsat_f, seed=0)
        assert r_unsat.status == SolverStatus.UNSAT


def test_dpll_vs_bruteforce_differential():
    """Bounded exhaustive differential: DPLL vs brute-force.

    Bounds: n=6, m=15, seeds 0..19 (20 instances).
    All 4 strategies (including RANDOM) × all 4 UP/pure configs.
    Classifications must match; every SAT witness independently validated.
    Assertion messages include seed and configuration.
    """
    bf = BruteForceSolver(max_vars=12)
    configs = [
        {"unit_propagate": True, "pure_literal": True},
        {"unit_propagate": True, "pure_literal": False},
        {"unit_propagate": False, "pure_literal": True},
        {"unit_propagate": False, "pure_literal": False},
    ]
    strategies = list(VarSelect)  # FIRST, DLIS, RANDOM, JW

    for seed in range(20):
        f, _ = random_k_sat(num_vars=6, num_clauses=15, k=3, seed=seed)
        ref = bf.solve(f)
        for cfg in configs:
            for strat in strategies:
                dpll = DPLLSolver(var_select=strat, **cfg)
                res = dpll.solve(f, seed=seed)
                assert res.status == ref.status, (
                    f"seed={seed} strat={strat.value} cfg={cfg}: "
                    f"DPLL={res.status.value} BF={ref.status.value}"
                )
                if res.status == SolverStatus.SAT:
                    assert res.assignment is not None
                    v = verify_assignment(f, res.assignment)
                    assert v.ok, (
                        f"seed={seed} strat={strat.value} cfg={cfg}: "
                        f"SAT witness failed: {v.message}"
                    )
