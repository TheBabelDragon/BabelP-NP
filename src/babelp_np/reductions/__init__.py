"""Typed reduction interfaces."""

from .base import Reduction, ReductionResult, compose
from .sat_reductions import three_sat_to_sat, sat_to_three_sat

__all__ = [
    "Reduction",
    "ReductionResult",
    "compose",
    "three_sat_to_sat",
    "sat_to_three_sat",
]
