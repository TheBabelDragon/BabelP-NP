"""Strategy identifiers, genomes, and configuration schemas."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


@dataclass
class StrategyConfig:
    """Stable configuration for a solver strategy."""

    strategy_id: str
    version: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    deterministic_seed: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StrategyGenome:
    """Future-compatible genome representation for evolutionary experiments.

    Does not require MetaField. Used only as a data carrier.
    """

    genome_id: str
    version: str = "0.1.0"
    encoding: Dict[str, Any] = field(default_factory=dict)
    parent_ids: List[str] = field(default_factory=list)
    fitness: Optional[List[float]] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
