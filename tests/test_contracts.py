"""Tests for API contracts."""

from babelp_np.adapters.contracts import (
    ExperimentContract,
    validate_experiment_contract,
    SCHEMA_VERSION,
    BabelPrimeAdapterContract,
    MetaFieldAdapterContract,
)


def test_validate_ok():
    data = {
        "experiment_id": "exp-1",
        "schema_version": SCHEMA_VERSION,
        "experiment_type": "sat_solve",
        "input_artifact": {},
        "configuration": {},
        "random_seed": 0,
        "execution_metadata": {},
        "result_artifact": {},
        "verification_status": {},
        "provenance": {},
    }
    assert validate_experiment_contract(data) == []


def test_validate_missing():
    errors = validate_experiment_contract({"experiment_id": "x"})
    assert any("missing" in e for e in errors)


def test_adapter_stubs():
    bp = BabelPrimeAdapterContract()
    assert bp.schema_version == SCHEMA_VERSION
    mf = MetaFieldAdapterContract()
    assert mf.strategy_genome is None
