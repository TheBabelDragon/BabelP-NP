"""Tests for problem registry."""

from babelp_np.problems.registry import default_registry, ComplexityClass


def test_registered_problems():
    problems = default_registry.list_problems()
    assert "SAT@0.1.0" in problems
    assert "3-SAT@0.1.0" in problems
    assert "GraphColoring@0.1.0" in problems
    assert "Clique@0.1.0" in problems
    assert "SubsetSum@0.1.0" in problems


def test_sat_identity():
    spec = default_registry.get("SAT")
    assert spec.identity.complexity == ComplexityClass.NP_COMPLETE
    assert "Cook" in spec.identity.source_reference or "Levin" in spec.identity.source_reference
