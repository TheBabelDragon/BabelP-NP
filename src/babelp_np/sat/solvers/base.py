"""Base solver interface and result types."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence

from babelp_np.sat.formula import CNFFormula


class SolverStatus(str, Enum):
    SAT = "SAT"
    UNSAT = "UNSAT"
    UNKNOWN = "UNKNOWN"
    TIMEOUT = "TIMEOUT"
    ERROR = "ERROR"


@dataclass
class SolverResult:
    status: SolverStatus
    assignment: Optional[List[bool]] = None  # for SAT
    proof: Optional[Any] = None  # for UNSAT certificates (future)
    stats: Dict[str, Any] = field(default_factory=dict)
    solver_id: str = ""
    solver_version: str = "0.1.0"
    config: Dict[str, Any] = field(default_factory=dict)
    seed: Optional[int] = None

    def is_sat(self) -> bool:
        return self.status == SolverStatus.SAT

    def is_unsat(self) -> bool:
        return self.status == SolverStatus.UNSAT


class BaseSolver(ABC):
    """Abstract SAT solver."""

    solver_id: str = "base"
    solver_version: str = "0.1.0"

    @abstractmethod
    def solve(
        self,
        formula: CNFFormula,
        seed: Optional[int] = None,
        **kwargs: Any,
    ) -> SolverResult:
        ...

    def get_config(self) -> Dict[str, Any]:
        return {}
