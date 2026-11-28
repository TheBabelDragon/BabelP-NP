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

### DPLLSolver (v0.1.1)

- Unit propagation
- Pure literal elimination (optional)
- Variable selection strategies:
  - `first` — lowest unassigned index
  - `dlis` — dynamic largest individual sum
  - `jw` — Jeroslow-Wang
  - `random` — seeded RNG
- Deterministic given strategy + seed

#### Backtracking (corrected)

Before each decision the **complete** assignment state is snapshotted.
On failure of a branch the snapshot is restored in full (decision variable,
unit-propagated literals, and pure-literal assignments). Sibling branches
therefore cannot observe leaked assignments from a failed branch.

Statistics (nodes, decisions, propagations, conflicts) are cumulative and
are **not** rolled back with the assignment state.

### Future (v0.2+)

- CDCL with conflict analysis and clause learning

## Invariants

- SAT results always include a verifiable assignment.
- UNSAT from DPLL means the search tree was exhausted under the solver’s
  semantics; independent confirmation requires either a bounded exhaustive
  check or an explicit cross-check against a reference solver.
- Solver-reported status and verification level are recorded separately.
