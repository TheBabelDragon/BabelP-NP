"""DPLL SAT solver with unit propagation and pure literal elimination.

Backtracking restores the complete assignment state (decision + propagations
+ pure literals) so that assignments cannot leak across sibling branches.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from babelp_np.sat.formula import CNFFormula, Clause, evaluate_cnf
from .base import BaseSolver, SolverResult, SolverStatus


class VarSelect(str, Enum):
    FIRST = "first"
    DLIS = "dlis"  # dynamic largest individual sum (simple)
    RANDOM = "random"
    JW = "jw"  # Jeroslow-Wang


@dataclass
class Stats:
    nodes: int = 0
    decisions: int = 0
    propagations: int = 0
    conflicts: int = 0
    pure_literals: int = 0


class DPLLSolver(BaseSolver):
    """Classic DPLL with unit propagation and pure literal elimination.

    Deterministic given a fixed variable-selection strategy and seed
    (seed only affects RANDOM strategy).

    Assignment state is snapshotted before each decision and fully restored
    on backtrack, preventing leakage of unit-propagated or pure-literal
    assignments into sibling branches.
    """

    solver_id = "dpll"
    solver_version = "0.1.1"

    def __init__(
        self,
        var_select: VarSelect | str = VarSelect.FIRST,
        pure_literal: bool = True,
        unit_propagate: bool = True,
    ) -> None:
        if isinstance(var_select, str):
            var_select = VarSelect(var_select)
        self.var_select = var_select
        self.pure_literal = pure_literal
        self.unit_propagate = unit_propagate

    def get_config(self) -> Dict[str, Any]:
        return {
            "var_select": self.var_select.value,
            "pure_literal": self.pure_literal,
            "unit_propagate": self.unit_propagate,
        }

    def solve(
        self,
        formula: CNFFormula,
        seed: Optional[int] = None,
        **kwargs: Any,
    ) -> SolverResult:
        import random

        rng = random.Random(seed)
        stats = Stats()
        # Working assignment: None = unassigned, True/False = value
        assignment: List[Optional[bool]] = [None] * formula.num_vars

        def clause_to_set(c: Clause) -> Set[Tuple[int, bool]]:
            return {(lit.var - 1, lit.positive) for lit in c.literals}

        clauses: List[Set[Tuple[int, bool]]] = [
            clause_to_set(c) for c in formula.clauses
        ]

        def snapshot() -> List[Optional[bool]]:
            return list(assignment)

        def restore(snap: List[Optional[bool]]) -> None:
            for i, v in enumerate(snap):
                assignment[i] = v

        def is_satisfied(clause: Set[Tuple[int, bool]]) -> bool:
            for v, pos in clause:
                val = assignment[v]
                if val is not None and ((pos and val) or (not pos and not val)):
                    return True
            return False

        def is_falsified(clause: Set[Tuple[int, bool]]) -> bool:
            for v, pos in clause:
                val = assignment[v]
                if val is None:
                    return False
                if (pos and val) or (not pos and not val):
                    return False
            return True

        def remaining_lits(clause: Set[Tuple[int, bool]]) -> List[Tuple[int, bool]]:
            out = []
            for v, pos in clause:
                if assignment[v] is None:
                    out.append((v, pos))
            return out

        def unit_propagate() -> Optional[bool]:
            """Returns False on conflict, True if progress, None if nothing."""
            changed = False
            while True:
                units: List[Tuple[int, bool]] = []
                for cl in clauses:
                    if is_satisfied(cl):
                        continue
                    rem = remaining_lits(cl)
                    if len(rem) == 0:
                        stats.conflicts += 1
                        return False
                    if len(rem) == 1:
                        units.append(rem[0])
                if not units:
                    return True if changed else None
                for v, pos in units:
                    if assignment[v] is not None:
                        if assignment[v] != pos:
                            stats.conflicts += 1
                            return False
                        continue
                    assignment[v] = pos
                    stats.propagations += 1
                    changed = True

        def pure_literal_elim() -> bool:
            """Assign pure literals. Returns True if any assignment made."""
            pos_count = [0] * formula.num_vars
            neg_count = [0] * formula.num_vars
            for cl in clauses:
                if is_satisfied(cl):
                    continue
                for v, pos in remaining_lits(cl):
                    if pos:
                        pos_count[v] += 1
                    else:
                        neg_count[v] += 1
            changed = False
            for v in range(formula.num_vars):
                if assignment[v] is not None:
                    continue
                if pos_count[v] > 0 and neg_count[v] == 0:
                    assignment[v] = True
                    stats.pure_literals += 1
                    changed = True
                elif neg_count[v] > 0 and pos_count[v] == 0:
                    assignment[v] = False
                    stats.pure_literals += 1
                    changed = True
            return changed

        def select_var() -> Optional[int]:
            unassigned = [i for i in range(formula.num_vars) if assignment[i] is None]
            if not unassigned:
                return None
            if self.var_select == VarSelect.FIRST:
                return unassigned[0]
            if self.var_select == VarSelect.RANDOM:
                return rng.choice(unassigned)
            if self.var_select == VarSelect.DLIS:
                scores = [0] * formula.num_vars
                for cl in clauses:
                    if is_satisfied(cl):
                        continue
                    for v, _ in remaining_lits(cl):
                        scores[v] += 1
                return max(unassigned, key=lambda v: scores[v])
            if self.var_select == VarSelect.JW:
                scores = [0.0] * formula.num_vars
                for cl in clauses:
                    if is_satisfied(cl):
                        continue
                    rem = remaining_lits(cl)
                    w = 2.0 ** (-len(rem))
                    for v, _ in rem:
                        scores[v] += w
                return max(unassigned, key=lambda v: scores[v])
            return unassigned[0]

        def all_satisfied() -> bool:
            return all(is_satisfied(cl) for cl in clauses)

        def dpll() -> bool:
            stats.nodes += 1

            # Unit propagation + pure literals (iteratively)
            if self.unit_propagate:
                while True:
                    res = unit_propagate()
                    if res is False:
                        return False
                    if res is None:
                        break
                    if self.pure_literal:
                        pure_literal_elim()

            if self.pure_literal:
                pure_literal_elim()
                if self.unit_propagate:
                    res = unit_propagate()
                    if res is False:
                        return False

            if all_satisfied():
                return True

            for cl in clauses:
                if is_falsified(cl):
                    stats.conflicts += 1
                    return False

            var = select_var()
            if var is None:
                return all_satisfied()

            # Snapshot complete state before decision
            stats.decisions += 1
            pre_decision = snapshot()

            # Branch True
            assignment[var] = True
            if dpll():
                return True

            # Restore complete pre-decision state (not just the decision var)
            restore(pre_decision)

            # Branch False
            assignment[var] = False
            if dpll():
                return True

            # Both failed — restore again before returning
            restore(pre_decision)
            return False

        sat = dpll()
        if sat:
            final = [False if a is None else a for a in assignment]
            if not evaluate_cnf(formula, final):
                return SolverResult(
                    status=SolverStatus.ERROR,
                    stats={
                        "nodes": stats.nodes,
                        "decisions": stats.decisions,
                        "propagations": stats.propagations,
                        "conflicts": stats.conflicts,
                        "error": "Internal consistency failure",
                    },
                    solver_id=self.solver_id,
                    solver_version=self.solver_version,
                    config=self.get_config(),
                    seed=seed,
                )
            return SolverResult(
                status=SolverStatus.SAT,
                assignment=final,
                stats={
                    "nodes": stats.nodes,
                    "decisions": stats.decisions,
                    "propagations": stats.propagations,
                    "conflicts": stats.conflicts,
                    "pure_literals": stats.pure_literals,
                },
                solver_id=self.solver_id,
                solver_version=self.solver_version,
                config=self.get_config(),
                seed=seed,
            )
        else:
            return SolverResult(
                status=SolverStatus.UNSAT,
                stats={
                    "nodes": stats.nodes,
                    "decisions": stats.decisions,
                    "propagations": stats.propagations,
                    "conflicts": stats.conflicts,
                    "pure_literals": stats.pure_literals,
                },
                solver_id=self.solver_id,
                solver_version=self.solver_version,
                config=self.get_config(),
                seed=seed,
            )
