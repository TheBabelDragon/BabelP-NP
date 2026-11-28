# SAT Engine

## Formula Representation

- `Literal(var: int, positive: bool)` — 1-based variable indices
- `Clause` — list of literals
- `CNFFormula(num_vars, clauses)`

## DIMACS

- `parse_dimacs(text) → CNFFormula`
- `to_dimacs(formula) → str`

## Solvers

### BruteForceSolver

- Exhaustive 2ⁿ enumeration
- Bounded by `max_vars` (default 22)
- Reference oracle for correctness

### DPLLSolver

- Unit propagation
- Pure literal elimination (optional)
- Variable selection strategies:
  - `first` — lowest unassigned index
  - `dlis` — dynamic largest individual sum
  - `jw` — Jeroslow-Wang
  - `random` — seeded RNG
- Deterministic given strategy + seed

### Future (v0.2+)

- CDCL with conflict analysis and clause learning

## Invariants

- SAT results always include a verifiable assignment
- UNSAT from DPLL is exhaustive for the explored tree; independent confirmation uses the brute-force reference on bounded instances
