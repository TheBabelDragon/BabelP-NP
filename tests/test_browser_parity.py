"""Parity tests: Python reference vs shared vectors used by the browser lab."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from babelp_np.problems.sat import verify_sat_witness
from babelp_np.sat.dimacs import parse_dimacs
from babelp_np.certificates.interface import _instance_hash
from babelp_np.certificates.drat import check_drat, check_addition, ProofProfile

VECTORS = Path(__file__).resolve().parents[1] / "shared" / "test_vectors" / "browser_lab_v01.json"


@pytest.fixture(scope="module")
def vectors():
    data = json.loads(VECTORS.read_text())
    return {v["id"]: v for v in data["vectors"]}


def test_contradiction_hash(vectors):
    v = vectors["contradiction_units"]
    f = parse_dimacs(v["dimacs"])
    assert _instance_hash(f) == v["instance_hash"]
    assert check_drat(f, v["drat_empty"]).valid is True


def test_simple_sat_hash_and_witness(vectors):
    v = vectors["simple_sat"]
    f = parse_dimacs(v["dimacs"])
    assert _instance_hash(f) == v["instance_hash"]
    assert verify_sat_witness(f, v["witness"]) is True
    assert check_drat(f, "0\n").valid is False


def test_planted_vector(vectors):
    v = vectors["planted_n8_m16_s7"]
    f = parse_dimacs(v["dimacs"])
    assert _instance_hash(f) == v["instance_hash"]
    assert verify_sat_witness(f, v["witness"]) is True


def test_random_vector_hash(vectors):
    v = vectors["random_k3_n8_m20_s42"]
    f = parse_dimacs(v["dimacs"])
    assert _instance_hash(f) == v["instance_hash"]


def test_rat_only_drup_rejection(vectors):
    v = vectors["rat_only_addition"]
    clauses = [frozenset(c) for c in v["clauses"]]
    ok_d, _ = check_addition(clauses, tuple(v["candidate"]), profile=ProofProfile.DRAT)
    ok_u, _ = check_addition(clauses, tuple(v["candidate"]), profile=ProofProfile.DRUP)
    assert ok_d is v["drat_ok"]
    assert ok_u is v["drup_ok"]
    assert ok_u is False
