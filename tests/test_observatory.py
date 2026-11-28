"""Tests for measurement and experiment records."""

from babelp_np.foundry.generators import random_k_sat
from babelp_np.observatory.metrics import measure_solver_run
from babelp_np.sat.solvers.dpll import DPLLSolver


def test_measure_solver_run():
    f, prov = random_k_sat(5, 12, seed=0)
    solver = DPLLSolver()
    rec = measure_solver_run(
        solver, f, "test-exp", seed=0, extra_provenance=prov.to_dict()
    )
    assert rec.experiment_id == "test-exp"
    assert rec.schema_version == "0.1.0"
    assert rec.result_status in ("SAT", "UNSAT")
    assert "runtime_seconds" in rec.metrics
    assert rec.instance_hash
    assert rec.verification.get("ok") is not None
