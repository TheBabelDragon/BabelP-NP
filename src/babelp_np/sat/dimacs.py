"""DIMACS CNF import/export."""

from __future__ import annotations

from typing import List, TextIO

from .formula import CNFFormula, Literal, Clause


def parse_dimacs(text: str) -> CNFFormula:
    """Parse a DIMACS CNF string into a CNFFormula."""
    num_vars = 0
    clauses: List[Clause] = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("c"):
            continue
        if line.startswith("p"):
            parts = line.split()
            if len(parts) >= 4 and parts[1] == "cnf":
                num_vars = int(parts[2])
            continue
        nums = [int(x) for x in line.split() if x != "0"]
        if not nums:
            continue
        lits = []
        for n in nums:
            if n > 0:
                lits.append(Literal(n, True))
            elif n < 0:
                lits.append(Literal(-n, False))
        if lits:
            clauses.append(Clause(lits))
    return CNFFormula(num_vars, clauses)


def to_dimacs(formula: CNFFormula, comment: str = "") -> str:
    """Serialize CNFFormula to DIMACS CNF format."""
    lines: List[str] = []
    if comment:
        for c in comment.splitlines():
            lines.append(f"c {c}")
    lines.append(f"p cnf {formula.num_vars} {len(formula.clauses)}")
    for clause in formula.clauses:
        parts = [str(lit) for lit in clause.literals]
        parts.append("0")
        lines.append(" ".join(parts))
    return "\n".join(lines) + "\n"
