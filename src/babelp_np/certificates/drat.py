"""Independent DRAT / DRUP certificate checker.

DRAT (Deletion Resolution Asymmetric Tautology)
  - Additions must be RUP or RAT (with pivot).
  - Deletions remove existing clauses.
  - Empty clause must be derived.
  - Fresh variables (beyond the original CNF bound) may appear in valid
    RAT/RUP additions; the original CNF variable bound is NOT imposed as a
    universal certificate limit.

DRUP (Deletion Reverse Unit Propagation)
  - RUP-only profile: additions must be RUP. RAT-only additions are rejected.
  - Same deletion and empty-clause rules as DRAT.

Malformed tokens, zero literals, and invalid formula variable references
are always rejected. Directly constructed DRATCertificate objects are
validated before checking (same rules as parse_drat).
"""

from __future__ import annotations

import hashlib
import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from babelp_np.sat.formula import CNFFormula, Clause, Literal

Lit = int
ClauseF = frozenset


class ProofProfile(str, Enum):
    """Certificate checking profile."""

    DRAT = "drat"  # RUP or RAT additions
    DRUP = "drup"  # RUP-only additions


def resolve_profile(profile: object) -> ProofProfile:
    """Coerce *profile* to ProofProfile or raise ValueError.

    Strings must match enum values exactly (case-insensitive). Arbitrary
    values never silently fall back to DRAT.
    """
    if isinstance(profile, ProofProfile):
        return profile
    if isinstance(profile, str):
        key = profile.strip().lower()
        for member in ProofProfile:
            if member.value == key:
                return member
        raise ValueError(
            f"Invalid proof profile {profile!r}; "
            f"expected one of {[m.value for m in ProofProfile]}"
        )
    raise ValueError(
        f"Invalid proof profile type {type(profile).__name__}: {profile!r}; "
        f"expected ProofProfile or str"
    )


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
        return {
            "valid": self.valid,
            "message": self.message,
            "steps_checked": self.steps_checked,
            "empty_clause_derived": self.empty_clause_derived,
            "runtime_seconds": self.runtime_seconds,
            **self.details,
        }


def _validate_literals(lits: Sequence[Lit], *, ctx: str = "clause") -> None:
    """Reject zero and non-int encodings. Fresh vars (large indices) allowed."""
    for lit in lits:
        if not isinstance(lit, int) or isinstance(lit, bool):
            raise ValueError(f"Invalid literal type in {ctx}: {lit!r}")
        if lit == 0:
            raise ValueError(f"Zero literal inside {ctx}")


def validate_certificate_structure(cert: DRATCertificate) -> None:
    """Validate a (possibly hand-built) certificate before checking."""
    if not isinstance(cert.lines, list):
        raise ValueError("Certificate lines must be a list")
    for idx, line in enumerate(cert.lines):
        if not isinstance(line, DRATLine):
            raise ValueError(f"Certificate line {idx} is not a DRATLine")
        if not isinstance(line.literals, tuple):
            raise ValueError(f"Certificate line {idx}: literals must be a tuple")
        _validate_literals(line.literals, ctx=f"line {idx}")


def parse_drat(text: str, *, max_var: Optional[int] = None) -> DRATCertificate:
    """Parse textual DRAT/DRUP.

    max_var, if set, rejects literals with |lit| > max_var at parse time.
    Full DRAT checking does not require max_var (fresh variables allowed).
    """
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
            raise ValueError(
                f"Malformed DRAT line (non-integer literal): {raw_line!r}"
            ) from e
        for lit in lits:
            if lit == 0:
                raise ValueError(f"Zero literal inside clause: {raw_line!r}")
            if max_var is not None and abs(lit) > max_var:
                raise ValueError(
                    f"Variable index {abs(lit)} exceeds max_var={max_var}: {raw_line!r}"
                )
        lines.append(DRATLine(is_delete=is_delete, literals=lits, raw=raw_line))
    return DRATCertificate(lines=lines, source=text)


def serialize_drat(cert: DRATCertificate) -> str:
    out: List[str] = []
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


def validate_formula(formula: object) -> None:
    """Hard-validate CNFFormula structure before checking.

    Raises ValueError on any structural defect. Callers convert to
    DRATCheckResult rather than letting exceptions escape the public API.
    """
    if not isinstance(formula, CNFFormula):
        raise ValueError(
            f"Expected CNFFormula, got {type(formula).__name__}"
        )
    if not isinstance(formula.num_vars, int) or isinstance(formula.num_vars, bool):
        raise ValueError(
            f"num_vars must be a non-negative int, got {formula.num_vars!r}"
        )
    if formula.num_vars < 0:
        raise ValueError(f"num_vars must be non-negative, got {formula.num_vars}")
    if not isinstance(formula.clauses, list):
        raise ValueError(
            f"clauses must be a list, got {type(formula.clauses).__name__}"
        )
    for ci, clause in enumerate(formula.clauses):
        if not isinstance(clause, Clause):
            raise ValueError(
                f"clauses[{ci}] must be Clause, got {type(clause).__name__}"
            )
        if not isinstance(clause.literals, list):
            raise ValueError(
                f"clauses[{ci}].literals must be a list, "
                f"got {type(clause.literals).__name__}"
            )
        for li, lit in enumerate(clause.literals):
            if not isinstance(lit, Literal):
                raise ValueError(
                    f"clauses[{ci}].literals[{li}] must be Literal, "
                    f"got {type(lit).__name__}"
                )
            if not isinstance(lit.var, int) or isinstance(lit.var, bool):
                raise ValueError(
                    f"Literal var must be positive int, got {lit.var!r}"
                )
            if lit.var < 1:
                raise ValueError(
                    f"Literal var must be >= 1, got {lit.var}"
                )
            if lit.var > formula.num_vars:
                raise ValueError(
                    f"Formula literal var={lit.var} outside 1..{formula.num_vars}"
                )
            if not isinstance(lit.positive, bool):
                raise ValueError(
                    f"Literal polarity must be bool, got {lit.positive!r}"
                )


def _validate_formula_vars(formula: CNFFormula) -> None:
    """Backward-compatible alias."""
    validate_formula(formula)


def unit_propagate_conflict(
    clauses: Sequence[ClauseF], assumptions: Set[Lit]
) -> bool:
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


def has_rat(
    clauses: Sequence[ClauseF], candidate: ClauseF, pivot: Lit
) -> bool:
    """RAT on pivot: pivot in candidate; every resolvent on -pivot is RUP/tautology."""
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


def check_addition(
    clauses: Sequence[ClauseF],
    literals: Tuple[Lit, ...],
    *,
    profile: object = ProofProfile.DRAT,
) -> Tuple[bool, str]:
    """Validate an addition under the given proof profile."""
    profile = resolve_profile(profile)
    candidate = frozenset(literals)
    if has_rup(clauses, candidate):
        return True, "rup"
    if profile == ProofProfile.DRUP:
        return False, "not RUP (DRUP rejects RAT-only additions)"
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
    """Independent DRAT/DRUP checker."""

    checker_id = "babelp_drat"
    checker_version = "0.2.1"

    def check(
        self,
        formula: CNFFormula,
        certificate: DRATCertificate,
        *,
        profile: object = ProofProfile.DRAT,
    ) -> DRATCheckResult:
        t0 = time.perf_counter()
        try:
            profile = resolve_profile(profile)
        except ValueError as e:
            return DRATCheckResult(
                valid=False,
                message=str(e),
                runtime_seconds=time.perf_counter() - t0,
                details={"error": "invalid_profile"},
            )
        try:
            validate_formula(formula)
            validate_certificate_structure(certificate)
        except ValueError as e:
            return DRATCheckResult(
                valid=False,
                message=str(e),
                runtime_seconds=time.perf_counter() - t0,
                details={"error": "invalid_input"},
            )

        bag: Counter = Counter(_formula_clauses(formula))
        steps = 0
        empty_derived = any(len(c) == 0 for c in bag)

        if not certificate.lines:
            elapsed = time.perf_counter() - t0
            return DRATCheckResult(
                valid=empty_derived,
                message=(
                    "Empty certificate accepted (formula contains empty clause)"
                    if empty_derived
                    else "Empty certificate rejected: formula has no empty clause"
                ),
                steps_checked=0,
                empty_clause_derived=empty_derived,
                runtime_seconds=elapsed,
                details={"profile": profile.value},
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
                        message=(
                            f"Delete of non-present clause at step {idx}: "
                            f"{sorted(cl_set)}"
                        ),
                        steps_checked=steps,
                        empty_clause_derived=empty_derived,
                        runtime_seconds=time.perf_counter() - t0,
                        details={"step": idx, "clause": sorted(cl_set)},
                    )
                bag[cl_set] -= 1
                if bag[cl_set] == 0:
                    del bag[cl_set]
                continue

            ok, reason = check_addition(
                current_clauses(), line.literals, profile=profile
            )
            if not ok:
                return DRATCheckResult(
                    valid=False,
                    message=(
                        f"Clause at step {idx} fails {profile.value.upper()} "
                        f"({reason}): {sorted(cl_set)}"
                    ),
                    steps_checked=steps,
                    empty_clause_derived=empty_derived,
                    runtime_seconds=time.perf_counter() - t0,
                    details={
                        "step": idx,
                        "clause": sorted(cl_set),
                        "reason": reason,
                        "profile": profile.value,
                    },
                )
            bag[cl_set] += 1
            if len(cl_set) == 0:
                empty_derived = True

        elapsed = time.perf_counter() - t0
        if not empty_derived:
            return DRATCheckResult(
                valid=False,
                message="Certificate did not derive the empty clause",
                steps_checked=steps,
                empty_clause_derived=False,
                runtime_seconds=elapsed,
                details={"profile": profile.value},
            )
        return DRATCheckResult(
            valid=True,
            message=(
                f"{profile.value.upper()} certificate verified: "
                "empty clause derived"
            ),
            steps_checked=steps,
            empty_clause_derived=True,
            runtime_seconds=elapsed,
            details={
                "final_clause_count": sum(bag.values()),
                "profile": profile.value,
            },
        )


def check_drat(
    formula: CNFFormula,
    text: str,
    *,
    profile: object = ProofProfile.DRAT,
) -> DRATCheckResult:
    """Parse + check. Fresh variables allowed (no max_var at parse)."""
    try:
        profile = resolve_profile(profile)
    except ValueError as e:
        return DRATCheckResult(
            valid=False,
            message=str(e),
            steps_checked=0,
            details={"error": "invalid_profile"},
        )
    try:
        cert = parse_drat(text)
    except ValueError as e:
        return DRATCheckResult(
            valid=False,
            message=f"Malformed DRAT certificate: {e}",
            steps_checked=0,
        )
    return DRATChecker().check(formula, cert, profile=profile)


def check_drup(formula: CNFFormula, text: str) -> DRATCheckResult:
    """DRUP profile: RUP-only additions."""
    return check_drat(formula, text, profile=ProofProfile.DRUP)
