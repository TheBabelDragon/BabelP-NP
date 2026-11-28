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


def _has_unit_clause(formula: CNFFormula) -> bool:
    return any(len(c) == 1 for c in formula.clauses)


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
# ===========================================================================


def test_backtrack_multiple_unit_propagations():
    """Failed branch performs multiple unit propagations then conflicts;
    alternate branch succeeds with different values.

    Clauses (no root-level units):
      C1: (¬x1 ∨ x2)     — under x1=True: unit x2=True
      C2: (¬x1 ∨ x3)     — under x1=True: unit x3=True
      C3: (¬x2 ∨ ¬x3)    — with x2=x3=True → conflict
      C4: (x1 ∨ x2)      — under x1=False: unit x2=True

    Sequence (FIRST, pure_literal=False):
      Decide x1=True → UP sets x2, x3 → C3 falsified → conflict.
      Restore complete state.
      Decide x1=False → UP sets x2=True → SAT (x3 free).

    Stats must show propagations ≥ 2 and conflicts ≥ 1 before success.
    """
    f = CNFFormula(3)
    f.add_clause(Literal(1, False), Literal(2, True))   # ¬x1 ∨ x2
    f.add_clause(Literal(1, False), Literal(3, True))   # ¬x1 ∨ x3
    f.add_clause(Literal(2, False), Literal(3, False))  # ¬x2 ∨ ¬x3
    f.add_clause(Literal(1, True), Literal(2, True))    # x1 ∨ x2

    assert not _has_unit_clause(f)

    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT

    dpll = DPLLSolver(
        var_select=VarSelect.FIRST,
        pure_literal=False,
        unit_propagate=True,
    )
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT, f"Expected SAT, got {r.status}"
    assert r.assignment is not None
    assert verify_assignment(f, r.assignment).ok
    assert r.assignment[0] is False
    assert r.assignment[1] is True
    # Failed branch must have propagated and conflicted
    assert r.stats["propagations"] >= 2
    assert r.stats["conflicts"] >= 1
    assert r.stats["decisions"] >= 1


def test_backtrack_pure_literal_reassign():
    """Pure literal assigned only inside a failed decision branch; alternate succeeds.

    Clauses (no root-level units; x2 is not pure at root):
      C1: (¬x1 ∨ x2 ∨ x3)     — under x1=True: (x2 ∨ x3)
      C2: (¬x1 ∨ x2 ∨ ¬x3)    — under x1=True: (x2 ∨ ¬x3)
            ⇒ x2 appears only positively → pure x2=True
      C3: (¬x1 ∨ x4 ∨ x5)
      C4: (¬x1 ∨ x4 ∨ ¬x5)
      C5: (¬x1 ∨ ¬x4 ∨ x5)
      C6: (¬x1 ∨ ¬x4 ∨ ¬x5)  — under x1=True: all (x4,x5) combos → conflict
            after pure assigns x2 (conflict is independent of x2)
      C7: (x1 ∨ ¬x2)          — under x1=False: unit x2=False (reassign)
      C8: (x1 ∨ x4)           — under x1=False: unit x4=True → SAT

    At root x2 appears in C1/C2 (pos) and C7 (neg) → not pure.
    Pure assignment of x2 occurs only after deciding x1=True.
    That branch then conflicts on x4/x5. Restore must clear the pure
    assignment so the x1=False branch can set x2=False.

    Evidence:
      pure_literal=True  → stats['pure_literals'] ≥ 1, SAT, x2=False
      pure_literal=False → still SAT (conflict found via decisions on x4)
    """
    f = CNFFormula(5)
    f.add_clause(Literal(1, False), Literal(2, True), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(2, True), Literal(3, False))
    f.add_clause(Literal(1, False), Literal(4, True), Literal(5, True))
    f.add_clause(Literal(1, False), Literal(4, True), Literal(5, False))
    f.add_clause(Literal(1, False), Literal(4, False), Literal(5, True))
    f.add_clause(Literal(1, False), Literal(4, False), Literal(5, False))
    f.add_clause(Literal(1, True), Literal(2, False))   # x1 ∨ ¬x2
    f.add_clause(Literal(1, True), Literal(4, True))    # x1 ∨ x4

    assert not _has_unit_clause(f)

    bf = BruteForceSolver()
    assert bf.solve(f).status == SolverStatus.SAT

    # With pure-literal elimination: pure must fire in the failed branch
    dpll_pure = DPLLSolver(
        var_select=VarSelect.FIRST,
        pure_literal=True,
        unit_propagate=True,
    )
    r_pure = dpll_pure.solve(f)
    assert r_pure.status == SolverStatus.SAT
    assert verify_assignment(f, r_pure.assignment).ok
    assert r_pure.stats["pure_literals"] >= 1, (
        "pure-literal elimination must assign at least once inside the "
        "failed x1=True branch"
    )
    assert r_pure.stats["conflicts"] >= 1
    assert r_pure.assignment[0] is False  # x1=False on success path
    assert r_pure.assignment[1] is False  # x2 reassigned to False

    # Without pure-literal elimination: still SAT via decisions
    dpll_no_pure = DPLLSolver(
        var_select=VarSelect.FIRST,
        pure_literal=False,
        unit_propagate=True,
    )
    r_np = dpll_no_pure.solve(f)
    assert r_np.status == SolverStatus.SAT
    assert verify_assignment(f, r_np.assignment).ok
    assert r_np.stats["pure_literals"] == 0


def test_nested_decisions_two_levels():
    """FIRST strategy makes ≥2 genuine nested decisions; no root-level units.

    Clauses (all binary or longer; no units at root):
      # x1=True branch — residual 2-SAT that forces a second decision,
      # then conflicts for both values of x2:
      C1: (¬x1 ∨ x2 ∨ x3)
      C2: (¬x1 ∨ x2 ∨ ¬x3)
      C3: (¬x1 ∨ ¬x2 ∨ x3)
      C4: (¬x1 ∨ ¬x2 ∨ ¬x3)
            After x1=True residual is (x2∨x3),(x2∨¬x3),(¬x2∨x3),(¬x2∨¬x3).
            No unit clauses yet → decide x2 → both values conflict via UP.

      # x1=False branch — needs a second decision on x2, then SAT:
      C5: (x1 ∨ x2 ∨ x3)
      C6: (x1 ∨ ¬x2 ∨ ¬x3)
            After x1=False residual is (x2∨x3),(¬x2∨¬x3).
            No units → decide x2=True → UP sets x3=True → SAT.

    Evidence: decisions ≥ 2, conflicts ≥ 1, witness verified, BF agrees.
    """
    f = CNFFormula(3)
    f.add_clause(Literal(1, False), Literal(2, True), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(2, True), Literal(3, False))
    f.add_clause(Literal(1, False), Literal(2, False), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(2, False), Literal(3, False))
    f.add_clause(Literal(1, True), Literal(2, True), Literal(3, True))
    f.add_clause(Literal(1, True), Literal(2, False), Literal(3, False))

    assert not _has_unit_clause(f)

    bf = BruteForceSolver()
    ref = bf.solve(f)
    assert ref.status == SolverStatus.SAT, "fixture must be SAT"

    dpll = DPLLSolver(
        var_select=VarSelect.FIRST,
        pure_literal=False,
        unit_propagate=True,
    )
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT
    assert verify_assignment(f, r.assignment).ok
    assert r.assignment[0] is False  # success path uses x1=False
    # At least two decisions: x1 at root, x2 nested under a branch
    assert r.stats["decisions"] >= 2, (
        f"expected ≥2 decisions for nested depth, got {r.stats['decisions']}"
    )
    assert r.stats["conflicts"] >= 1, "failed branch must record a conflict"


def test_both_branches_fail_unsat():
    """Both decision branches fail; final UNSAT agrees with brute force.

    Clauses:
      C1: (x1 ∨ x2)
      C2: (x1 ∨ ¬x2)
      C3: (¬x1 ∨ x3)
      C4: (¬x1 ∨ ¬x3)

    x1=True → UP x3 and ¬x3 → conflict.
    x1=False → UP x2 and ¬x2 → conflict.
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
    """
    bf = BruteForceSolver(max_vars=12)
    configs = [
        {"unit_propagate": True, "pure_literal": True},
        {"unit_propagate": True, "pure_literal": False},
        {"unit_propagate": False, "pure_literal": True},
        {"unit_propagate": False, "pure_literal": False},
    ]
    strategies = list(VarSelect)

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
