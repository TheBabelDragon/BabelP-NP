"""Initial acceptance SAT research demonstration.

Demonstrates:
1. Identical inputs → identical deterministic results
2. SAT witnesses independently verify
3. DPLL agrees with brute force on bounded instances
4. Solver strategies can be compared fairly
5. Held-out instances evaluated separately
6. Failed/interrupted runs recorded accurately

Verification status is recorded separately from solver-reported status.
UNSAT without proof remains visibly unverified.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

from babelp_np.foundry.generators import random_k_sat, planted_sat, near_threshold_sat
from babelp_np.observatory.metrics import measure_solver_run, ExperimentRecord
from babelp_np.sat.solvers.brute_force import BruteForceSolver
from babelp_np.sat.solvers.dpll import DPLLSolver, VarSelect
from babelp_np.sat.solvers.base import SolverStatus
from babelp_np.verification.verifier import verify_assignment


def run_demo(output_dir: str = "artifacts") -> Dict[str, Any]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    records: List[ExperimentRecord] = []
    summary: Dict[str, Any] = {
        "determinism_check": None,
        "agreement_check": None,
        "strategy_comparison": [],
        "held_out": [],
        "verification_failures": 0,
    }

    # --- 1. Determinism: same seed → same result ---
    f1, prov1 = random_k_sat(8, 30, k=3, seed=42)
    dpll = DPLLSolver(var_select=VarSelect.FIRST)
    r1 = measure_solver_run(dpll, f1, "det-1", seed=42, extra_provenance=prov1.to_dict())
    r2 = measure_solver_run(dpll, f1, "det-2", seed=42, extra_provenance=prov1.to_dict())
    records.extend([r1, r2])
    summary["determinism_check"] = {
        "same_status": r1.result_status == r2.result_status,
        "same_nodes": r1.metrics["nodes"] == r2.metrics["nodes"],
        "same_hash": r1.instance_hash == r2.instance_hash,
    }

    # --- 2 & 3. Brute force vs DPLL agreement on bounded instances ---
    # Use exhaustive_unsat where n is small so UNSAT can be verified.
    bf = BruteForceSolver(max_vars=12)
    agreement = []
    for seed in range(5):
        f, prov = random_k_sat(8, 25, k=3, seed=seed)
        ref = bf.solve(f, seed=seed)
        dpll_res = measure_solver_run(
            dpll,
            f,
            f"agree-{seed}",
            seed=seed,
            reference_result=ref,
            extra_provenance=prov.to_dict(),
            exhaustive_unsat=(ref.status == SolverStatus.UNSAT),
        )
        records.append(dpll_res)
        v = dpll_res.verification
        agreement.append({
            "seed": seed,
            "bf_status": ref.status.value,
            "dpll_status": dpll_res.result_status,
            "agree": ref.status.value == dpll_res.result_status,
            "verification_ok": v.get("ok", False),
            "verification_level": v.get("level", "unverified"),
            "verification_method": v.get("method", "none"),
        })
        if ref.status == SolverStatus.SAT and ref.assignment:
            wv = verify_assignment(f, ref.assignment)
            if not wv.ok:
                summary["verification_failures"] += 1
    summary["agreement_check"] = agreement

    # --- 4. Strategy comparison ---
    strategies = [
        VarSelect.FIRST,
        VarSelect.DLIS,
        VarSelect.JW,
    ]
    f_cmp, prov_cmp = near_threshold_sat(10, k=3, seed=7)
    for strat in strategies:
        solver = DPLLSolver(var_select=strat)
        rec = measure_solver_run(
            solver,
            f_cmp,
            f"strat-{strat.value}",
            seed=7,
            extra_provenance=prov_cmp.to_dict(),
        )
        records.append(rec)
        v = rec.verification
        summary["strategy_comparison"].append({
            "strategy": strat.value,
            "status": rec.result_status,
            "nodes": rec.metrics["nodes"],
            "decisions": rec.metrics["decisions"],
            "runtime": rec.metrics["runtime_seconds"],
            "verification_ok": v.get("ok", False),
            "verification_level": v.get("level", "unverified"),
            "verification_method": v.get("method", "none"),
        })

    # --- 5. Held-out instances (different distribution) ---
    for seed in range(3):
        f_h, prov_h, planted = planted_sat(8, 20, k=3, seed=100 + seed)
        rec = measure_solver_run(
            dpll,
            f_h,
            f"heldout-{seed}",
            seed=100 + seed,
            extra_provenance={**prov_h.to_dict(), "distribution": "planted"},
        )
        records.append(rec)
        wv = verify_assignment(f_h, planted)
        v = rec.verification
        summary["held_out"].append({
            "seed": 100 + seed,
            "status": rec.result_status,
            "planted_verifies": wv.ok,
            "verification_ok": v.get("ok", False),
            "verification_level": v.get("level", "unverified"),
            "verification_method": v.get("method", "none"),
        })

    # --- Export JSON and CSV ---
    json_path = out / "demo_results.json"
    with open(json_path, "w") as fh:
        json.dump(
            {
                "summary": summary,
                "records": [r.to_dict() for r in records],
            },
            fh,
            indent=2,
            sort_keys=True,
        )

    csv_path = out / "demo_results.csv"
    with open(csv_path, "w", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=[
                "experiment_id",
                "solver_id",
                "solver_version",
                "result_status",
                "verification_ok",
                "verification_level",
                "verification_method",
                "nodes",
                "decisions",
                "runtime_seconds",
                "instance_hash",
                "seed",
            ],
        )
        writer.writeheader()
        for r in records:
            v = r.verification
            writer.writerow({
                "experiment_id": r.experiment_id,
                "solver_id": r.solver_id,
                "solver_version": r.solver_version,
                "result_status": r.result_status,
                "verification_ok": v.get("ok"),
                "verification_level": v.get("level"),
                "verification_method": v.get("method"),
                "nodes": r.metrics.get("nodes"),
                "decisions": r.metrics.get("decisions"),
                "runtime_seconds": r.metrics.get("runtime_seconds"),
                "instance_hash": r.instance_hash,
                "seed": r.seed,
            })

    # Console report
    print("=" * 60)
    print("BabelP-NP Acceptance Demonstration (Genesis v0.1)")
    print("=" * 60)
    print(f"\nDeterminism: {summary['determinism_check']}")
    print(f"\nAgreement (BF vs DPLL):")
    for a in agreement:
        print(
            f"  seed={a['seed']}: BF={a['bf_status']} DPLL={a['dpll_status']} "
            f"agree={a['agree']} level={a['verification_level']} "
            f"method={a['verification_method']}"
        )
    print(f"\nStrategy comparison:")
    for s in summary["strategy_comparison"]:
        print(
            f"  {s['strategy']}: status={s['status']} nodes={s['nodes']} "
            f"decisions={s['decisions']} t={s['runtime']:.4f}s "
            f"level={s['verification_level']}"
        )
    print(f"\nHeld-out (planted):")
    for h in summary["held_out"]:
        print(
            f"  seed={h['seed']}: status={h['status']} "
            f"planted_ok={h['planted_verifies']} level={h['verification_level']}"
        )
    print(f"\nVerification failures: {summary['verification_failures']}")
    print(f"\nArtifacts written to {json_path} and {csv_path}")
    print(
        "\nNOTE: Solver status and verification level are recorded separately. "
        "UNSAT without proof remains unverified. "
        "These results are empirical observations, not proofs about P vs NP."
    )
    return summary


def main() -> None:
    run_demo()


if __name__ == "__main__":
    main()
