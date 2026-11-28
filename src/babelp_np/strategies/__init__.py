"""Experimental solver strategy interface for multi-objective research.

Prepares an adapter boundary for future MetaField Genesis integration
without making MetaField a dependency.
"""

from .base import StrategyConfig, StrategyGenome

__all__ = ["StrategyConfig", "StrategyGenome"]
