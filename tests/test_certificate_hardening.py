"""Final provenance and input hardening tests."""

from __future__ import annotations

import pytest

from babelp_np.sat.formula import CNFFormula, Clause, Literal
from babelp_np.certificates import (
    CertificateRecord,
    CertificateFormat,
    DRATChecker,
    ProofProfile,
    check_drat,
    parse_drat,
    resolve_profile,
    validate_formula,
    verify_certificate,
)
from babelp_np.certificates.schema import _deep_freeze


def contradiction() -> CNFFormula:
    f = CNFFormula(1)
    f.clauses.append(Clause([Literal(1, True)]))
    f.clauses.append(Clause([Literal(1, False)]))
    return f


def test_deep_freeze_nested_list_dict_set():
    raw = {
        "a": [1, {"b": [2, 3]}, {4, 5}],
        "c": {"d": {"e": [6]}},
    }
    frozen = _deep_freeze(raw)
    with pytest.raises(TypeError):
        frozen["x"] = 1  # type: ignore[index]
    with pytest.raises(TypeError):
        frozen["a"][0] = 99  # type: ignore[index]
    with pytest.raises(TypeError):
        frozen["a"][1]["b"] = 0  # type: ignore[index]
    assert isinstance(frozen["a"][2], frozenset)
    with pytest.raises(TypeError):
        frozen["c"]["d"]["e"] = []  # type: ignore[index]


def test_certificate_record_details_deeply_immutable():
    nested = {
        "steps": [{"clause": [1, -2], "meta": {"ok": True}}],
        "tags": {"alpha", "beta"},
    }
    rec = CertificateRecord(
        format=CertificateFormat.DRAT.value,
        valid=True,
        details=nested,
    )
    with pytest.raises(TypeError):
        rec.details["steps"] = []  # type: ignore[index]
    with pytest.raises(TypeError):
        rec.details["steps"][0]["clause"][0] = 99  # type: ignore[index]
    with pytest.raises(TypeError):
        rec.details["steps"][0]["meta"]["ok"] = False  # type: ignore[index]
    nested["steps"].append({"injected": True})
    assert len(rec.details["steps"]) == 1


def test_to_dict_to_json_deterministic():
    rec = CertificateRecord(
        format="drat",
        valid=True,
        certificate_hash="abc",
        instance_hash="def",
        details={"z": 1, "a": [3, 2, 1], "m": {"y": 2, "x": 1}},
        steps_checked=2,
    )
    assert rec.to_dict() == rec.to_dict()
    assert rec.to_json() == rec.to_json()
    d1 = rec.to_dict()
    d1["details"]["z"] = 999
    assert rec.details["z"] == 1


def test_resolve_profile_accepts_enum_and_str():
    assert resolve_profile(ProofProfile.DRAT) is ProofProfile.DRAT
    assert resolve_profile("drup") is ProofProfile.DRUP
    assert resolve_profile("DRAT") is ProofProfile.DRAT


def test_resolve_profile_rejects_invalid():
    with pytest.raises(ValueError, match="Invalid proof profile"):
        resolve_profile("lrat")
    with pytest.raises(ValueError, match="Invalid proof profile"):
        resolve_profile("bogus")
    with pytest.raises(ValueError, match="Invalid proof profile"):
        resolve_profile(123)
    with pytest.raises(ValueError, match="Invalid proof profile"):
        resolve_profile(None)


def test_checker_rejects_invalid_profile_structured():
    f = contradiction()
    result = DRATChecker().check(f, parse_drat("0\n"), profile="not-a-profile")
    assert result.valid is False
    assert "Invalid proof profile" in result.message
    assert result.details.get("error") == "invalid_profile"


def test_check_drat_rejects_invalid_profile_no_exception():
    f = contradiction()
    result = check_drat(f, "0\n", profile="xyz")
    assert result.valid is False
    assert "Invalid proof profile" in result.message


def test_invalid_string_profile_does_not_become_drat():
    f = contradiction()
    result = check_drat(f, "0\n", profile="rup")
    assert result.valid is False
    assert result.details.get("error") == "invalid_profile"


def test_validate_formula_rejects_wrong_type():
    with pytest.raises(ValueError, match="Expected CNFFormula"):
        validate_formula("not a formula")


def test_validate_formula_rejects_negative_num_vars():
    f = contradiction()
    f.num_vars = -1
    with pytest.raises(ValueError, match="non-negative"):
        validate_formula(f)


def test_validate_formula_rejects_bool_num_vars():
    f = contradiction()
    f.num_vars = True  # type: ignore[assignment]
    with pytest.raises(ValueError, match="num_vars"):
        validate_formula(f)


def test_validate_formula_rejects_bad_clause_type():
    f = contradiction()
    f.clauses.append("bad")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="must be Clause"):
        validate_formula(f)


def test_validate_formula_rejects_zero_var_literal():
    f = CNFFormula(1)
    lit = Literal(1, True)
    object.__setattr__(lit, "var", 0)
    f.clauses.append(Clause([lit]))
    with pytest.raises(ValueError, match=">= 1"):
        validate_formula(f)


def test_validate_formula_rejects_out_of_bound_var():
    f = CNFFormula(1)
    f.clauses.append(Clause([Literal(2, True)]))
    with pytest.raises(ValueError, match="outside"):
        validate_formula(f)


def test_validate_formula_rejects_non_bool_polarity():
    f = contradiction()
    object.__setattr__(f.clauses[0].literals[0], "positive", "yes")
    with pytest.raises(ValueError, match="polarity must be bool"):
        validate_formula(f)


def test_checker_malformed_formula_returns_invalid_not_crash():
    f = contradiction()
    f.num_vars = -5
    result = DRATChecker().check(f, parse_drat("0\n"))
    assert result.valid is False
    assert "non-negative" in result.message
    assert result.details.get("error") == "invalid_input"


def test_checker_wrong_formula_type_returns_invalid():
    result = DRATChecker().check("nope", parse_drat("0\n"))  # type: ignore[arg-type]
    assert result.valid is False
    assert "CNFFormula" in result.message


def test_verify_certificate_still_works_on_valid():
    f = contradiction()
    rec = verify_certificate(f, "0\n")
    assert rec.valid is True
    with pytest.raises(TypeError):
        rec.details["injected"] = 1  # type: ignore[index]
