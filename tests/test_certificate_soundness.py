"""Adversarial certificate soundness tests (formula binding, DRUP, RAT, fresh vars)."""

from __future__ import annotations

import pytest

from babelp_np.sat.formula import CNFFormula, Clause, Literal
from babelp_np.certificates import (
    parse_drat,
    DRATChecker,
    DRATCertificate,
    DRATLine,
    ProofProfile,
    verify_certificate,
    CertificateFormat,
    CertificateRecord,
    check_drat,
    check_drup,
    validate_certificate_structure,
)
from babelp_np.certificates.drat import has_rup, has_rat, check_addition
from babelp_np.certificates.interface import _instance_hash


def contradiction() -> CNFFormula:
    f = CNFFormula(1)
    f.clauses.append(Clause([Literal(1, True)]))
    f.clauses.append(Clause([Literal(1, False)]))
    return f


def non_vacuous_rat_formula() -> CNFFormula:
    f = CNFFormula(2)
    f.clauses.append(Clause([Literal(1, False), Literal(2, True)]))
    f.clauses.append(Clause([Literal(2, True)]))
    return f


def test_forged_instance_hash_rejected():
    f = contradiction()
    forged = "0" * 64
    rec = verify_certificate(f, "0\n", instance_hash=forged)
    assert rec.valid is False
    assert "does not match formula" in rec.verification_message
    assert rec.instance_hash == _instance_hash(f)
    assert rec.instance_hash != forged


def test_forged_hash_matching_expected_still_rejected():
    f = contradiction()
    forged = "ab" * 32
    rec = verify_certificate(
        f, "0\n", instance_hash=forged, expected_instance_hash=forged
    )
    assert rec.valid is False
    assert rec.instance_hash == _instance_hash(f)


def test_expected_hash_compared_to_computed_formula():
    f = contradiction()
    real = _instance_hash(f)
    assert verify_certificate(f, "0\n", expected_instance_hash=real).valid is True
    bad = verify_certificate(f, "0\n", expected_instance_hash="deadbeef" * 8)
    assert bad.valid is False
    assert bad.instance_hash == real


def test_drup_rejects_rat_only_addition():
    clauses = [frozenset([-1, 2]), frozenset([2])]
    ok_drat, reason_drat = check_addition(clauses, (1,), profile=ProofProfile.DRAT)
    ok_drup, reason_drup = check_addition(clauses, (1,), profile=ProofProfile.DRUP)
    assert ok_drat is True and reason_drat.startswith("rat")
    assert ok_drup is False
    assert "DRUP" in reason_drup or "RUP" in reason_drup


def test_drup_rejects_rat_via_full_checker():
    f = non_vacuous_rat_formula()
    r_drup = check_drup(f, "1 0\n0\n")
    assert r_drup.valid is False
    assert "DRUP" in r_drup.message or "RUP" in r_drup.message


def test_drup_format_label_not_drat():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format=CertificateFormat.DRUP)
    assert rec.valid is True
    assert rec.format == "drup"


def test_drat_format_label():
    f = contradiction()
    rec = verify_certificate(f, "0\n", format=CertificateFormat.DRAT)
    assert rec.valid is True
    assert rec.format == "drat"


def test_non_vacuous_rat_helpers():
    clauses = [frozenset([-1, 2]), frozenset([2])]
    assert has_rup(clauses, frozenset([1])) is False
    assert has_rat(clauses, frozenset([1]), 1) is True


def test_invalid_rat_resolvent_fails():
    clauses = [frozenset([-1, 2])]
    assert has_rup(clauses, frozenset([1])) is False
    assert has_rat(clauses, frozenset([1]), 1) is False
    f = CNFFormula(2)
    f.clauses.append(Clause([Literal(1, False), Literal(2, True)]))
    result = check_drat(f, "1 0\n0\n")
    assert result.valid is False


def test_tautological_resolvent_handled():
    clauses = [frozenset([-1, -2])]
    assert has_rat(clauses, frozenset([1, 2]), 1) is True


def test_fresh_variable_rat_addition():
    clauses = [frozenset([-1, 2]), frozenset([2])]
    ok, reason = check_addition(clauses, (99,), profile=ProofProfile.DRAT)
    assert ok is True and "rat" in reason
    f = non_vacuous_rat_formula()
    result = DRATChecker().check(f, parse_drat("99 0\n"), profile=ProofProfile.DRAT)
    assert "exceeds" not in result.message.lower()


def test_fresh_var_in_full_unsat_proof():
    f = contradiction()
    result = check_drat(f, "99 0\n0\n")
    assert result.valid is True


def test_direct_malformed_certificate_rejected_by_checker():
    f = contradiction()
    bad = DRATCertificate(lines=[DRATLine(is_delete=False, literals=(0,))])
    result = DRATChecker().check(f, bad)
    assert result.valid is False
    assert "Zero" in result.message or "zero" in result.message.lower()


def test_validate_certificate_structure_rejects_bad_line_type():
    bad = DRATCertificate(lines=["not a line"])  # type: ignore
    with pytest.raises(ValueError):
        validate_certificate_structure(bad)


def test_certificate_record_immutable():
    f = contradiction()
    rec = verify_certificate(f, "0\n")
    with pytest.raises(Exception):
        rec.valid = False  # type: ignore[misc]
    with pytest.raises(Exception):
        rec.details["injected"] = True  # type: ignore[index]
