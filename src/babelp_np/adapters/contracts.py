"""Common experiment contract and adapter stubs."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

SCHEMA_VERSION = "0.1.0"


@dataclass
class ExperimentContract:
    """Common Experiment Contract (docs/contracts)."""

    experiment_id: str
    schema_version: str
    experiment_type: str
    input_artifact: Dict[str, Any]
    configuration: Dict[str, Any]
    random_seed: Optional[int]
    execution_metadata: Dict[str, Any]
    result_artifact: Dict[str, Any]
    verification_status: Dict[str, Any]
    provenance: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_experiment_contract(data: Dict[str, Any]) -> List[str]:
    """Validate a contract dict; return list of errors (empty = ok)."""
    errors = []
    required = [
        "experiment_id",
        "schema_version",
        "experiment_type",
        "input_artifact",
        "configuration",
        "execution_metadata",
        "result_artifact",
        "verification_status",
        "provenance",
    ]
    for key in required:
        if key not in data:
            errors.append(f"missing field: {key}")
    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(
            f"schema_version mismatch: expected {SCHEMA_VERSION}, got {data.get('schema_version')}"
        )
    return errors


# --- Adapter interface stubs (no live dependencies) ---

@dataclass
class BabelPrimeAdapterContract:
    """Consume factorization / prime-testing results. No internal imports."""

    schema_version: str = SCHEMA_VERSION
    job_request: Optional[Dict[str, Any]] = None
    factorization_result: Optional[Dict[str, Any]] = None
    prime_test_result: Optional[Dict[str, Any]] = None
    verification_artifact: Optional[Dict[str, Any]] = None


@dataclass
class SpacetimeAdapterContract:
    schema_version: str = SCHEMA_VERSION
    experiment_definition: Optional[Dict[str, Any]] = None
    observables: Optional[Dict[str, Any]] = None
    reproducibility_metadata: Optional[Dict[str, Any]] = None
    result_artifact: Optional[Dict[str, Any]] = None


@dataclass
class ThroneRoomAdapterContract:
    """Expose experiment manifests and results. Not a runtime dependency."""

    schema_version: str = SCHEMA_VERSION
    experiment_manifest: Optional[Dict[str, Any]] = None
    execution_request: Optional[Dict[str, Any]] = None
    resource_limits: Optional[Dict[str, Any]] = None
    progress_events: List[Dict[str, Any]] = field(default_factory=list)
    completion_record: Optional[Dict[str, Any]] = None
    result_artifact: Optional[Dict[str, Any]] = None


@dataclass
class MetaFieldAdapterContract:
    """Future-compatible strategy genome interface. No MetaField dependency."""

    schema_version: str = SCHEMA_VERSION
    strategy_genome: Optional[Dict[str, Any]] = None
    organism_evaluation_request: Optional[Dict[str, Any]] = None
    fitness_vector: Optional[List[float]] = None
    evaluation_result: Optional[Dict[str, Any]] = None
    reproducibility_metadata: Optional[Dict[str, Any]] = None
