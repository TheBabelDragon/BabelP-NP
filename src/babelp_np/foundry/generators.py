"""Configurable SAT instance generators with provenance."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional, Tuple

from babelp_np.sat.formula import CNFFormula, Literal, Clause


@dataclass
class GeneratorProvenance:
    generator: str
    version: str
    seed: int
    parameters: Dict[str, Any]
    instance_hash: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _hash_formula(f: CNFFormula) -> str:
    payload = json.dumps(f.to_dict(), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def random_k_sat(
    num_vars: int,
    num_clauses: int,
    k: int = 3,
    seed: int = 0,
) -> Tuple[CNFFormula, GeneratorProvenance]:
    """Uniform random k-SAT."""
    import random

    rng = random.Random(seed)
    formula = CNFFormula(num_vars)
    for _ in range(num_clauses):
        vars_ = rng.sample(range(1, num_vars + 1), k)
        lits = [Literal(v, rng.choice([True, False])) for v in vars_]
        formula.clauses.append(Clause(lits))

    prov = GeneratorProvenance(
        generator="random_k_sat",
        version="0.1.0",
        seed=seed,
        parameters={"num_vars": num_vars, "num_clauses": num_clauses, "k": k},
        instance_hash=_hash_formula(formula),
    )
    return formula, prov


def planted_sat(
    num_vars: int,
    num_clauses: int,
    k: int = 3,
    seed: int = 0,
) -> Tuple[CNFFormula, GeneratorProvenance, List[bool]]:
    """Planted-solution k-SAT: generate a random assignment then sample clauses consistent with it."""
    import random

    rng = random.Random(seed)
    assignment = [rng.choice([True, False]) for _ in range(num_vars)]
    formula = CNFFormula(num_vars)

    attempts = 0
    max_attempts = num_clauses * 100
    while len(formula.clauses) < num_clauses and attempts < max_attempts:
        attempts += 1
        vars_ = rng.sample(range(1, num_vars + 1), k)
        lits = [Literal(v, rng.choice([True, False])) for v in vars_]
        # Keep only if satisfied by planted assignment
        sat = False
        for lit in lits:
            val = assignment[lit.var - 1]
            if (lit.positive and val) or (not lit.positive and not val):
                sat = True
                break
        if sat:
            formula.clauses.append(Clause(lits))

    prov = GeneratorProvenance(
        generator="planted_sat",
        version="0.1.0",
        seed=seed,
        parameters={"num_vars": num_vars, "num_clauses": num_clauses, "k": k},
        instance_hash=_hash_formula(formula),
    )
    return formula, prov, assignment


def near_threshold_sat(
    num_vars: int,
    k: int = 3,
    ratio: Optional[float] = None,
    seed: int = 0,
) -> Tuple[CNFFormula, GeneratorProvenance]:
    """Generate near the satisfiability threshold (approx 4.26 for 3-SAT)."""
    if ratio is None:
        # Approximate thresholds
        thresholds = {2: 1.0, 3: 4.26, 4: 9.93}
        ratio = thresholds.get(k, 4.26)
    num_clauses = int(ratio * num_vars)
    return random_k_sat(num_vars, num_clauses, k, seed)
