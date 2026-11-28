"""Tests for CNF formula, evaluation, and DIMACS."""

import pytest
from babelp_np.sat.formula import CNFFormula, Literal, Clause, evaluate_cnf, verify_sat_witness
from babelp_np.sat.dimacs import parse_dimacs, to_dimacs


def test_literal_negation():
    lit = Literal(1, True)
    assert (-lit).positive is False
    assert (-(-lit)).positive is True


def test_evaluate_sat():
    f = CNFFormula(2)
    f.add_clause(Literal(1, True), Literal(2, False))
    f.add_clause(Literal(1, False))
    # assignment: x1=False, x2=False → second clause ok, first: ¬x2 true
    assert evaluate_cnf(f, [False, False]) is True
    # x1=True, x2=True → first clause: x1 true; second fails
    assert evaluate_cnf(f, [True, True]) is False


def test_verify_witness():
    f = CNFFormula(1)
    f.add_clause(Literal(1, True))
    assert verify_sat_witness(f, [True]) is True
    assert verify_sat_witness(f, [False]) is False


def test_dimacs_roundtrip():
    f = CNFFormula(3)
    f.add_clause(Literal(1, True), Literal(2, False), Literal(3, True))
    f.add_clause(Literal(1, False))
    text = to_dimacs(f, comment="test")
    f2 = parse_dimacs(text)
    assert f2.num_vars == 3
    assert len(f2.clauses) == 2
    assert evaluate_cnf(f, [True, False, False]) == evaluate_cnf(f2, [True, False, False])


def test_serialize_deserialize():
    from babelp_np.problems.sat import serialize_cnf, deserialize_cnf
    f = CNFFormula(2)
    f.add_clause(Literal(1, True))
    s = serialize_cnf(f)
    f2 = deserialize_cnf(s)
    assert f2.num_vars == 2
    assert len(f2.clauses) == 1
