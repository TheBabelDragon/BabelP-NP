"""Independent DRAT checker: RUP, RAT (pivot), delete, empty-clause termination."""
from __future__ import annotations
import hashlib, time
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple
from babelp_np.sat.formula import CNFFormula, Clause, Literal

Lit = int
ClauseF = frozenset

@dataclass
class DRATLine:
    is_delete: bool
    literals: Tuple[Lit, ...]
    raw: str = ""
    def as_frozenset(self) -> ClauseF:
        return frozenset(self.literals)

@dataclass
class DRATCertificate:
    lines: List[DRATLine] = field(default_factory=list)
    source: str = ""
    format_hint: str = "drat"
    def content_bytes(self) -> bytes:
        return (self.source or serialize_drat(self)).encode("utf-8")
    def content_hash(self) -> str:
        return hashlib.sha256(self.content_bytes()).hexdigest()

@dataclass
class DRATCheckResult:
    valid: bool
    message: str
    steps_checked: int = 0
    empty_clause_derived: bool = False
    runtime_seconds: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)
    def to_dict(self) -> Dict[str, Any]:
        return {"valid": self.valid, "message": self.message, "steps_checked": self.steps_checked,
                "empty_clause_derived": self.empty_clause_derived, "runtime_seconds": self.runtime_seconds, **self.details}

def parse_drat(text: str, *, max_var: Optional[int] = None) -> DRATCertificate:
    lines: List[DRATLine] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("c") or line.startswith("s"):
            continue
        if line.upper() in ("DRAT", "DRUP", "LRAT"):
            continue
        tokens = line.split()
        if not tokens:
            continue
        is_delete = False
        if tokens[0] == "d":
            is_delete, tokens = True, tokens[1:]
        if not tokens or tokens[-1] != "0":
            raise ValueError(f"Malformed DRAT line (missing trailing 0): {raw_line!r}")
        try:
            lits = tuple(int(t) for t in tokens[:-1])
        except ValueError as e:
            raise ValueError(f"Malformed DRAT line (non-integer literal): {raw_line!r}") from e
        for lit in lits:
            if lit == 0:
                raise ValueError(f"Zero literal inside clause: {raw_line!r}")
            if max_var is not None and abs(lit) > max_var:
                raise ValueError(f"Variable index {abs(lit)} exceeds max_var={max_var}: {raw_line!r}")
        lines.append(DRATLine(is_delete=is_delete, literals=lits, raw=raw_line))
    return DRATCertificate(lines=lines, source=text)

def serialize_drat(cert: DRATCertificate) -> str:
    out = []
    for line in cert.lines:
        body = " ".join(str(x) for x in line.literals)
        if line.is_delete:
            out.append(f"d {body} 0" if body else "d 0")
        else:
            out.append(f"{body} 0" if body else "0")
    return "\n".join(out) + ("\n" if out else "")

def _lit_to_signed(lit: Literal) -> Lit:
    return lit.var if lit.positive else -lit.var

def _clause_to_fset(clause: Clause) -> ClauseF:
    return frozenset(_lit_to_signed(lit) for lit in clause.literals)

def _formula_clauses(formula: CNFFormula) -> List[ClauseF]:
    return [_clause_to_fset(c) for c in formula.clauses]

def _validate_formula_vars(formula: CNFFormula) -> None:
    for c in formula.clauses:
        for lit in c.literals:
            if lit.var < 1 or lit.var > formula.num_vars:
                raise ValueError(f"Formula literal var={lit.var} outside 1..{formula.num_vars}")

def unit_propagate_conflict(clauses: Sequence[ClauseF], assumptions: Set[Lit]) -> bool:
    assignment: Dict[int, bool] = {}
    for a in assumptions:
        v, pos = abs(a), a > 0
        if v in assignment and assignment[v] != pos:
            return True
        assignment[v] = pos
    changed = True
    while changed:
        changed = False
        for cl in clauses:
            satisfied, unassigned = False, []
            for lit in cl:
                v = abs(lit)
                if v in assignment:
                    val = assignment[v]
                    if (lit > 0 and val) or (lit < 0 and not val):
                        satisfied = True
                        break
                else:
                    unassigned.append(lit)
            if satisfied:
                continue
            if not unassigned:
                return True
            if len(unassigned) == 1:
                unit = unassigned[0]
                v, pos = abs(unit), unit > 0
                if v in assignment:
                    if assignment[v] != pos:
                        return True
                else:
                    assignment[v] = pos
                    changed = True
    return False

def is_tautology(clause: ClauseF) -> bool:
    return any(-lit in clause for lit in clause)

def has_rup(clauses: Sequence[ClauseF], candidate: ClauseF) -> bool:
    if is_tautology(candidate):
        return True
    return unit_propagate_conflict(clauses, {-lit for lit in candidate})

def has_rat(clauses: Sequence[ClauseF], candidate: ClauseF, pivot: Lit) -> bool:
    if pivot not in candidate:
        return False
    if has_rup(clauses, candidate):
        return True
    rest, neg = candidate - {pivot}, -pivot
    for d in clauses:
        if neg not in d:
            continue
        resolvent = rest | (d - {neg})
        if is_tautology(resolvent):
            continue
        if not has_rup(clauses, resolvent):
            return False
    return True

def check_addition(clauses: Sequence[ClauseF], literals: Tuple[Lit, ...]) -> Tuple[bool, str]:
    candidate = frozenset(literals)
    if has_rup(clauses, candidate):
        return True, "rup"
    if not literals:
        return False, "empty clause is not RUP"
    tried: Set[Lit] = set()
    for piv in literals:
        if piv in tried:
            continue
        tried.add(piv)
        if has_rat(clauses, candidate, piv):
            return True, f"rat:{piv}"
    return False, "neither RUP nor RAT"

class DRATChecker:
    checker_id = "babelp_drat"
    checker_version = "0.2.0"

    def check(self, formula: CNFFormula, certificate: DRATCertificate, *, strict_vars: bool = True) -> DRATCheckResult:
        t0 = time.perf_counter()
        try:
            _validate_formula_vars(formula)
        except ValueError as e:
            return DRATCheckResult(valid=False, message=str(e), runtime_seconds=time.perf_counter() - t0)
        max_var = formula.num_vars
        if strict_vars:
            for idx, line in enumerate(certificate.lines):
                for lit in line.literals:
                    if abs(lit) > max_var:
                        return DRATCheckResult(
                            valid=False,
                            message=f"Variable |{lit}| exceeds formula num_vars={max_var} at step {idx}",
                            steps_checked=idx, runtime_seconds=time.perf_counter() - t0,
                            details={"step": idx, "lit": lit},
                        )
        bag: Counter = Counter(_formula_clauses(formula))
        steps, empty_derived = 0, any(len(c) == 0 for c in bag)
        if not certificate.lines:
            elapsed = time.perf_counter() - t0
            return DRATCheckResult(
                valid=empty_derived,
                message=("Empty certificate accepted (formula contains empty clause)"
                         if empty_derived else "Empty certificate rejected: formula has no empty clause"),
                steps_checked=0, empty_clause_derived=empty_derived, runtime_seconds=elapsed,
            )

        def current_clauses() -> List[ClauseF]:
            return [c for c, n in bag.items() for _ in range(n)]

        for idx, line in enumerate(certificate.lines):
            steps += 1
            cl_set = line.as_frozenset()
            if line.is_delete:
                if bag[cl_set] <= 0:
                    return DRATCheckResult(
                        valid=False,
                        message=f"Delete of non-present clause at step {idx}: {sorted(cl_set)}",
                        steps_checked=steps, empty_clause_derived=empty_derived,
                        runtime_seconds=time.perf_counter() - t0,
                        details={"step": idx, "clause": sorted(cl_set)},
                    )
                bag[cl_set] -= 1
                if bag[cl_set] == 0:
                    del bag[cl_set]
                continue
            ok, reason = check_addition(current_clauses(), line.literals)
            if not ok:
                return DRATCheckResult(
                    valid=False,
                    message=f"Clause at step {idx} fails DRAT (RUP/RAT): {sorted(cl_set)} ({reason})",
                    steps_checked=steps, empty_clause_derived=empty_derived,
                    runtime_seconds=time.perf_counter() - t0,
                    details={"step": idx, "clause": sorted(cl_set), "reason": reason},
                )
            bag[cl_set] += 1
            if len(cl_set) == 0:
                empty_derived = True
        elapsed = time.perf_counter() - t0
        if not empty_derived:
            return DRATCheckResult(
                valid=False, message="Certificate did not derive the empty clause",
                steps_checked=steps, empty_clause_derived=False, runtime_seconds=elapsed,
            )
        return DRATCheckResult(
            valid=True, message="DRAT certificate verified: empty clause derived",
            steps_checked=steps, empty_clause_derived=True, runtime_seconds=elapsed,
            details={"final_clause_count": sum(bag.values())},
        )

def check_drat(formula: CNFFormula, text: str) -> DRATCheckResult:
    try:
        cert = parse_drat(text, max_var=formula.num_vars)
    except ValueError as e:
        return DRATCheckResult(valid=False, message=f"Malformed DRAT certificate: {e}", steps_checked=0)
    return DRATChecker().check(formula, cert)
