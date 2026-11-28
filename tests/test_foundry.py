"""Tests for instance generators."""

from babelp_np.foundry.generators import random_k_sat, planted_sat, near_threshold_sat
from babelp_np.verification.verifier import verify_assignment
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.sat.solvers.base import SolverStatus


def test_random_k_sat_determinism():
    f1, p1 = random_k_sat(5, 10, k=3, seed=123)
    f2, p2 = random_k_sat(5, 10, k=3, seed=123)
    assert p1.instance_hash == p2.instance_hash
    assert f1.num_vars == f2.num_vars
    assert len(f1.clauses) == len(f2.clauses)


def test_planted_sat_satisfiable():
    f, prov, assignment = planted_sat(6, 15, k=3, seed=42)
    assert verify_assignment(f, assignment).ok
    bf = BruteForceSolver()
    r = bf.solve(f)
    assert r.status == SolverStatus.SAT


def test_near_threshold():
    f, prov = near_threshold_sat(8, k=3, seed=1)
    assert f.num_vars == 8
    assert len(f.clauses) > 0
    assert prov.generator == "random_k_sat"
