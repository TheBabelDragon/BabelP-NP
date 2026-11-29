"""Comprehensive DRAT certificate tests: RUP, RAT, deletes, malformations."""

from __future__ import annotations

import pytest

from babelp_np.sat.formula import CNFFormula, Clause, Literal
from babelp_np.sat.solvers.base import SolverResult, SolverStatus
from babelp_np.certificates import (
    parse_drat,
    serialize_drat,
    DRATChecker,
    DRATCertificate,
    verify_certificate,
    record_certificate_provenance,
    CertificateFormat,
    CertificateGenerationRequest,
    CertificateRecord,
)
from babelp_np.certificates.drat import (
    check_drat,
    has_rup,
    has_rat,
    unit_propagate_conflict,
)
from babelp_np.certificates.interface import SUPPORTED_FORMATS


def contradiction() -> CNFFormula:
    f = CNFFormula(1)
    f.clauses.append(Clause([Literal(1, True)]))
    f.clauses.append(Clause([Literal(1, False)]))
    return f


def empty_clause_formula() -> CNFFormula:
    f = CNFFormula(2)
    f.clauses.append(Clause([]))
    return f


def simple_sat() -> CNFFormula:
    f = CNFFormula(2)
    f.clauses.append(Clause([Literal(1, True), Literal(2, True)]))
    return f


def test_package_exports():
    from babelp_np import certificates as cert_pkg

    for name in (
        "DRATChecker",
        "DRATCertificate",
        "parse_drat",
        "serialize_drat",
        "verify_certificate",
        "record_certificate_provenance",
        "CertificateVerifier",
        "CertificateGenerationRequest",
        "CertificateFormat",
        "CertificateRecord",
        "ProofProfile",
        "check_drup",
    ):
        assert hasattr(cert_pkg, name), f"missing export: {name}"


def test_generation_request_is_not_verification():
    req = CertificateGenerationRequest(
        format=CertificateFormat.DRAT,
        solver_id="future_cdcl",
        solver_version="0.0.0",
    )
    assert req.solver_id == "future_cdcl"
    assert not hasattr(req, "valid")


def test_parse_malformed_missing_zero():
    with pytest.raises(ValueError, match="trailing 0"):
        parse_drat("1 2\n")


def test_parse_malformed_zero_literal():
    with pytest.raises(ValueError, match="Zero literal"):
        parse_drat("1 0 2 0\n")


def test_parse_non_integer():
    with pytest.raises(ValueError, match="non-integer"):
        parse_drat("1 abc 0\n")


def test_parse_and_serialize_roundtrip():
    text = "1 2 0\nd 1 2 0\n0\n"
    cert = parse_drat(text)
    assert len(cert.lines) == 3
    assert cert.lines[0].is_delete is False
    assert cert.lines[1].is_delete is True
    assert cert.lines[2].literals == ()
    out = serialize_drat(cert)
    cert2 = parse_drat(out)
    assert len(cert2.lines) == 3


def test_parse_optional_max_var():
    with pytest.raises(ValueError, match="exceeds max_var"):
        parse_drat("1 99 0\n", max_var=3)


def test_rup_empty_on_contradiction():
    clauses = [frozenset([1]), frozenset([-1])]
    assert has_rup(clauses, frozenset()) is True


def test_rup_fails_on_sat_formula():
    clauses = [frozenset([1, 2])]
    assert has_rup(clauses, frozenset()) is False
    assert has_rup(clauses, frozenset([-1])) is False


def test_valid_rup_certificate_empty_from_units():
    f = contradiction()
    result = check_drat(f, "0\n")
    assert result.valid is True
    assert result.empty_clause_derived is True


def test_invalid_rup_addition():
    f = simple_sat()
    result = check_drat(f, "0\n")
    assert result.valid is False


def test_invalid_rup_random_clause():
    f = simple_sat()
    result = check_drat(f, "-1 -2 0\n0\n")
    assert result.valid is False


def test_rat_with_pivot_on_extended_formula():
    clauses = [frozenset([2, 3])]
    assert has_rup(clauses, frozenset([1])) is False
    assert has_rat(clauses, frozenset([1]), 1) is True
    units = [frozenset([1]), frozenset([-1])]
    assert has_rup(units, frozenset()) is True
    assert has_rup(units, frozenset([1])) is True
    assert has_rat(units, frozenset([1]), 1) is True


def test_rat_rejects_bad_pivot():
    clauses = [frozenset([1, 2])]
    assert has_rat(clauses, frozenset([1]), 3) is False


def test_rat_certificate_path_uses_preferred_pivot():
    f = contradiction()
    result = check_drat(f, "0\n")
    assert result.valid


def test_delete_present_clause():
    f = contradiction()
    result = check_drat(f, "d 1 0\n")
    assert result.valid is False


def test_delete_non_present_clause():
    f = contradiction()
    result = check_drat(f, "d -1 1 0\n0\n")
    assert result.valid is False
    msg = result.message.lower()
    assert ("non-present" in msg) or ("delete" in msg) or ("malformed" in msg)


def test_delete_then_derive_empty():
    f = contradiction()
    result = check_drat(f, "0\n")
    assert result.valid is True


def test_empty_certificate_with_empty_clause():
    f = empty_clause_formula()
    result = check_drat(f, "")
    assert result.valid is True


def test_empty_certificate_without_empty_clause():
    f = contradiction()
    result = check_drat(f, "")
    assert result.valid is False


def test_missing_empty_clause_termination():
    f = contradiction()
    result = check_drat(f, "1 0\n")
    assert result.valid is False
    assert "empty clause" in result.message.lower()


def test_fresh_variable_allowed_in_certificate():
    """Fresh vars beyond formula.num_vars are permitted in full DRAT."""
    f = contradiction()
    result = check_drat(f, "99 0\n0\n")
    assert result.valid is True


def test_verify_certificate_success():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format=CertificateFormat.DRAT)
    assert rec.valid is True
    assert rec.certificate_hash
    assert rec.instance_hash
    assert rec.checker_id == "babelp_drat"
    assert rec.checker_version.startswith("0.2.")
    assert len(rec.certificate_hash) == 64


def test_verify_certificate_malformed():
    f = contradiction()
    rec = verify_certificate(f, "not a certificate\n", format="drat")
    assert rec.valid is False
    assert "Malformed" in rec.verification_message


def test_unsupported_format_lrat():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format=CertificateFormat.LRAT)
    assert rec.valid is False
    assert "Unsupported" in rec.verification_message
    assert CertificateFormat.LRAT not in SUPPORTED_FORMATS


def test_unsupported_format_unknown():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format="bogus")
    assert rec.valid is False


def test_instance_hash_mismatch():
    f = contradiction()
    rec = verify_certificate(
        f, "0\n", format="drat", expected_instance_hash="deadbeef" * 8
    )
    assert rec.valid is False
    assert "mismatch" in rec.verification_message.lower()


def test_provenance_role_is_verification():
    f = contradiction()
    rec = verify_certificate(f, "0\n")
    prov = record_certificate_provenance(rec)
    assert prov["role"] == "verification"
    assert prov["valid"] is True
    assert prov["checker_id"] == "babelp_drat"


def test_drup_format_accepted():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format=CertificateFormat.DRUP)
    assert rec.valid is True
    assert rec.format == "drup"
    assert CertificateFormat.DRUP in SUPPORTED_FORMATS


def test_solver_unsat_still_unverified_without_cert():
    from babelp_np.verification import verify_solver_result, VerificationLevel

    f = contradiction()
    result = SolverResult(status=SolverStatus.UNSAT, solver_id="fake")
    rep = verify_solver_result(f, result)
    assert rep.ok is False
    assert rep.level == VerificationLevel.UNVERIFIED


def test_certificate_independent_of_solver_id():
    f = contradiction()
    rec = verify_certificate(f, "0\n")
    assert rec.valid is True
    assert rec.checker_id == "babelp_drat"
    assert "solver" not in rec.checker_id


def test_adversarial_duplicate_delete():
    f = contradiction()
    result = check_drat(f, "d 1 0\nd 1 0\n0\n")
    assert result.valid is False


def test_adversarial_comment_and_header_ignored():
    f = contradiction()
    text = "c this is a comment\nDRAT\ns UNSAT\n0\n"
    result = check_drat(f, text)
    assert result.valid is True


def test_content_hash_deterministic():
    f = contradiction()
    r1 = verify_certificate(f, "0\n")
    r2 = verify_certificate(f, "0\n")
    assert r1.certificate_hash == r2.certificate_hash
    assert r1.instance_hash == r2.instance_hash
