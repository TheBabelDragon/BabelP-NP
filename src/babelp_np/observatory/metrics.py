"""Resource accounting and experiment records."""

from __future__ import annotations

import hashlib
import json
import platform
import time
import tracemalloc
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from babelp_np.sat.formula import CNFFormula
from babelp_np.sat.solvers.base import BaseSolver, SolverResult
from babelp_np.verification.verifier import verify_solver_result, VerificationReport


@dataclass
class ResourceMetrics:
    runtime_seconds: float
    peak_memory_bytes: Optional[int] = None
    nodes: int = 0
    decisions: int = 0
    propagations: int = 0
    conflicts: int = 0
    instance_vars: int = 0
    instance_clauses: int = 0


@dataclass
class ExperimentRecord:
    experiment_id: str
    schema_version: str
    experiment_type: str
    solver_id: str
    solver_version: str
    solver_config: Dict[str, Any]
    seed: Optional[int]
    instance_hash: str
    instance_meta: Dict[str, Any]
    result_status: str  # solver-reported status
    verification: Dict[str, Any]  # ok, level, method, message, ...
    metrics: Dict[str, Any]
    provenance: Dict[str, Any]
    timestamp_start: str
    timestamp_end: str
    hardware: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)


def _instance_hash(formula: CNFFormula) -> str:
    payload = json.dumps(formula.to_dict(), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _hardware_meta() -> Dict[str, Any]:
    return {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
    }


def measure_solver_run(
    solver: BaseSolver,
    formula: CNFFormula,
    experiment_id: str,
    experiment_type: str = "sat_solve",
    seed: Optional[int] = None,
    reference_result: Optional[SolverResult] = None,
    extra_provenance: Optional[Dict[str, Any]] = None,
    *,
    exhaustive_unsat: bool = False,
) -> ExperimentRecord:
    """Run solver under measurement and produce a reproducible record.

    Verification is recorded separately from solver-reported status.
    UNSAT without proof or exhaustive check remains visibly unverified.
    """
    t0 = time.perf_counter()
    ts_start = datetime.now(timezone.utc).isoformat()
    tracemalloc.start()

    result = solver.solve(formula, seed=seed)

    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    t1 = time.perf_counter()
    ts_end = datetime.now(timezone.utc).isoformat()

    metrics = ResourceMetrics(
        runtime_seconds=t1 - t0,
        peak_memory_bytes=peak,
        nodes=result.stats.get("nodes", 0),
        decisions=result.stats.get("decisions", 0),
        propagations=result.stats.get("propagations", 0),
        conflicts=result.stats.get("conflicts", 0),
        instance_vars=formula.num_vars,
        instance_clauses=len(formula.clauses),
    )

    vrep = verify_solver_result(
        formula,
        result,
        reference=reference_result,
        exhaustive_unsat=exhaustive_unsat,
    )

    return ExperimentRecord(
        experiment_id=experiment_id,
        schema_version="0.1.0",
        experiment_type=experiment_type,
        solver_id=result.solver_id,
        solver_version=result.solver_version,
        solver_config=result.config,
        seed=seed,
        instance_hash=_instance_hash(formula),
        instance_meta={
            "num_vars": formula.num_vars,
            "num_clauses": len(formula.clauses),
        },
        result_status=result.status.value,
        verification=vrep.to_dict(),
        metrics=asdict(metrics),
        provenance=extra_provenance or {},
        timestamp_start=ts_start,
        timestamp_end=ts_end,
        hardware=_hardware_meta(),
    )
