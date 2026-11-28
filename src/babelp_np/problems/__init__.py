"""Problem registry and NP decision problem definitions."""

from .registry import ProblemRegistry, ProblemIdentity, ComplexityClass
from .sat import SATProblem, ThreeSATProblem
from .graph_coloring import GraphColoringProblem
from .clique import CliqueProblem
from .subset_sum import SubsetSumProblem

__all__ = [
    "ProblemRegistry",
    "ProblemIdentity",
    "ComplexityClass",
    "SATProblem",
    "ThreeSATProblem",
    "GraphColoringProblem",
    "CliqueProblem",
    "SubsetSumProblem",
]
