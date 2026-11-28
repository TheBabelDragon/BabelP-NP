"""SAT engine: formulas, solvers, DIMACS."""

from .formula import CNFFormula, Literal, Clause, evaluate_cnf, verify_sat_witness
from .dimacs import parse_dimacs, to_dimacs
from .solvers.base import SolverResult, SolverStatus
from .solvers.brute_force import BruteForceSolver
from .solvers.dpll import DPLLSolver

__all__ = [
    "CNFFormula",
    "Literal",
    "Clause",
    "evaluate_cnf",
    "verify_sat_witness",
    "parse_dimacs",
    "to_dimacs",
    "SolverResult",
    "SolverStatus",
    "BruteForceSolver",
    "DPLLSolver",
]
