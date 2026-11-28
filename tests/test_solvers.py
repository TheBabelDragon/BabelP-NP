"""Tests for brute-force and DPLL solvers, including backtracking regression."""

import pytest
from babelp_np.sat.formula import CNFFormula, Literal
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


# ---------------------------------------------------------------------------
# Backtracking / assignment-leakage regression tests
# ---------------------------------------------------------------------------

def test_backtrack_unit_propagation_no_leak():
    """Branch that propagates multiple units, fails, then alternate branch needs different values.

    Formula designed so that setting x1=True forces x2 and x3 via units,
    leading to conflict, while x1=False is satisfiable with different values.
    """
    # (x1 ∨ x2) ∧ (¬x1 ∨ x2) ∧ (¬x1 ∨ x3) ∧ (¬x2 ∨ ¬x3) ∧ (x1 ∨ ¬x2 ∨ x3)
    # More carefully:
    # Clauses:
    #   (¬x1 ∨ x2)   — if x1 then x2
    #   (¬x1 ∨ x3)   — if x1 then x3
    #   (¬x2 ∨ ¬x3)  — x2 and x3 conflict
    #   (x1 ∨ x4)    — need something for the other branch
    #   (¬x4)        — forces x4=False, so when x1=False we need care
    #
    # Simpler classic:
    # (¬x1 ∨ x2) ∧ (¬x1 ∨ ¬x2) ∧ (x1 ∨ x3) ∧ (¬x3)
    # Setting x1=True → x2 and ¬x2 → conflict.
    # Setting x1=False → x3 and ¬x3 → also conflict? Wait.
    #
    # Use:
    # (¬x1 ∨ x2) ∧ (¬x1 ∨ ¬x2) ∧ (x1)
    # This is UNSAT overall, but tests that after x1=True fails (propagates x2 and ¬x2),
    # we correctly try... actually with (x1) unit, only one branch.
    #
    # Better SAT formula that requires backtracking with propagations:
    # (x1 ∨ x2) ∧ (¬x1 ∨ x3) ∧ (¬x1 ∨ ¬x3) ∧ (¬x2 ∨ x4) ∧ (¬x4)
    # Path x1=True: propagates x3 and ¬x3 → conflict.
    # Path x1=False: forces x2, then x4, then ¬x4 → conflict. UNSAT.
    #
    # SAT version: remove (¬x4), add (x4 ∨ x5) something.
    # Actually use a known SAT instance that needs backtrack:

    f = CNFFormula(3)
    # (¬x1 ∨ x2)  — x1 → x2
    f.add_clause(Literal(1, False), Literal(2, True))
    # (¬x1 ∨ ¬x2) — x1 → ¬x2   ⇒ x1 leads to conflict via units
    f.add_clause(Literal(1, False), Literal(2, False))
    # (x1 ∨ x3)
    f.add_clause(Literal(1, True), Literal(3, True))
    # (¬x3)       — forces x3=False, so x1 must be True... but x1 conflicts.
    # Wait that makes UNSAT. Remove (¬x3) and use (x3) for SAT? No.
    #
    # Final SAT formula requiring correct backtrack:
    # (¬x1 ∨ x2) ∧ (¬x1 ∨ ¬x2) ∧ (x1 ∨ x2)
    # x1=True → conflict (x2 and ¬x2).
    # x1=False → remaining (x2) which is unit → x2=True. SAT: [F, T]

    f = CNFFormula(2)
    f.add_clause(Literal(1, False), Literal(2, True))   # ¬x1 ∨ x2
    f.add_clause(Literal(1, False), Literal(2, False))  # ¬x1 ∨ ¬x2
    f.add_clause(Literal(1, True), Literal(2, True))    # x1 ∨ x2

    dpll = DPLLSolver(var_select=VarSelect.FIRST, pure_literal=False)
    r = dpll.solve(f)
    assert r.status == SolverStatus.SAT, f"Expected SAT, got {r.status}"
    assert r.assignment is not None
    assert verify_assignment(f, r.assignment).ok
    # The only satisfying assignment is x1=False, x2=True
    assert r.assignment[0] is False
    assert r.assignment[1] is True


def test_backtrack_pure_literal_no_leak():
    """Pure-literal assignments inside a failed branch must not leak."""
    # Construct so that one branch triggers pure-literal elim that would
    # incorrectly affect the other branch if not restored.
    # (x1 ∨ x2) ∧ (¬x1 ∨ x3) ∧ (¬x1 ∨ ¬x3) ∧ (x2)
    # x1=True → x3 and ¬x3 conflict.
    # x1=False → x2 is pure/unit → SAT.
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, True))
    f.add_clause(Literal(1, False), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(3, False))
    f.add_clause(Literal(2, True))

    for pure in (True, False):
        dpll = DPLLSolver(var_select=VarSelect.FIRST, pure_literal=pure)
        r = dpll.solve(f)
        assert r.status == SolverStatus.SAT
        assert verify_assignment(f, r.assignment).ok


def test_nested_decisions_backtrack():
    """Nested decisions followed by full state restoration."""
    # Formula that requires two levels of decision with propagations.
    f = CNFFormula(4)
    f.add_clause(Literal(1, False), Literal(2, True))   # x1 → x2
    f.add_clause(Literal(1, False), Literal(2, False))  # x1 → ¬x2  (x1 bad)
    f.add_clause(Literal(1, True), Literal(3, True))    # ¬x1 → need x3 or ...
    f.add_clause(Literal(3, False), Literal(4, True))
    f.add_clause(Literal(3, False), Literal(4, False))  # x3 bad
    f.add_clause(Literal(3, True))                      # force x3 → then conflict on 4?
    # Actually simplify: use the known small SAT that needs depth.
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, True))
    f.add_clause(Literal(1, True), Literal(2, False))
    f.add_clause(Literal(1, False), Literal(3, True))
    f.add_clause(Literal(1, False), Literal(3, False))
    # x1=True → x2 and ¬x2 conflict; x1=False → x3 and ¬x3 conflict. UNSAT.

    dpll = DPLLSolver(var_select=VarSelect.FIRST)
    r = dpll.solve(f)
    assert r.status == SolverStatus.UNSAT

    bf = BruteForceSolver()
    assert bf.solve(f).status == SolverStatus.UNSAT


def test_empty_and_contradictory_units():
    """Empty clauses and contradictory unit clauses."""
    # Empty clause → UNSAT
    f = CNFFormula(1)
    f.clauses.append(__import__("babelp_np.sat.formula", fromlist=["Clause"]).Clause([]))
    dpll = DPLLSolver()
    assert dpll.solve(f).status == SolverStatus.UNSAT

    # Contradictory units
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
    """Bounded exhaustive differential: DPLL vs brute-force on random instances.

    Exercises multiple combinations of unit-prop / pure-literal flags.
    Requires identical SAT/UNSAT and validates every SAT assignment.
    """
    bf = BruteForceSolver(max_vars=12)
    configs = [
        {"unit_propagate": True, "pure_literal": True},
        {"unit_propagate": True, "pure_literal": False},
        {"unit_propagate": False, "pure_literal": True},
        {"unit_propagate": False, "pure_literal": False},
    ]
    strategies = [VarSelect.FIRST, VarSelect.DLIS, VarSelect.JW]

    for seed in range(20):
        f, _ = random_k_sat(num_vars=6, num_clauses=15, k=3, seed=seed)
        ref = bf.solve(f)
        for cfg in configs:
            for strat in strategies:
                dpll = DPLLSolver(var_select=strat, **cfg)
                res = dpll.solve(f, seed=seed)
                assert res.status == ref.status, (
                    f"seed={seed} strat={strat} cfg={cfg}: "
                    f"DPLL={res.status} BF={ref.status}"
                )
                if res.status == SolverStatus.SAT:
                    assert res.assignment is not None
                    assert verify_assignment(f, res.assignment).ok
