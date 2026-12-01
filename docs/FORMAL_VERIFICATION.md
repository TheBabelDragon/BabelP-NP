# Formal Verification

## What is implemented today

| Layer | Status |
|-------|--------|
| Python SAT witness verification | Implemented and tested |
| Independent DRAT / DRUP certificate checking (Python + browser) | Implemented; checker is independent of any solver in this repository |
| Lean 4 workspace (`lean/`) | Scaffold only — placeholder namespace and lakefile; **no proven theorems** |
| Proven Lean theorems | None claimed |

`lean/BabelPNP.lean` contains only comments and an empty namespace. Placeholder declarations are **not** completed proofs.

## Lean Workspace

A minimal Lean 4 workspace is prepared under `lean/` for future incremental formalization.

### Incremental formalization targets (future)

1. Boolean assignment semantics
2. CNF evaluation
3. SAT witness correctness
4. Small solver properties (e.g. unit propagation soundness)
5. Reduction correctness for SAT↔3-SAT
6. Restricted problem-family theorems

## Status (current)

- Workspace scaffold present
- No complete proofs yet
- Distinction between tested code and mechanically verified claims is enforced in documentation and experiment records

## Verification Levels (runtime)

| Level | Meaning |
|-------|---------|
| `verified` | SAT witness validated against the formula, **or** UNSAT established by bounded exhaustive enumeration, **or** independent DRAT/DRUP certificate accepted |
| `cross_checked` | An independent solver agrees on UNSAT; **not** a mathematical certificate |
| `unverified` | Claim recorded but not independently established |

An UNSAT claim without an exhaustive check or other supported certificate is **unverified**.
Solver-only UNSAT remains unverified.
Cross-check agreement is recorded as `cross_checked` and must not be silently promoted to `verified`.
DRAT and DRUP checking are independent of solver execution.

## Policy

Do not claim a general P vs NP resolution without a complete, independently scrutinized mathematical proof.
Empirical solver performance is never a complexity proof or lower bound.
Do not describe placeholder Lean declarations as completed proofs.
