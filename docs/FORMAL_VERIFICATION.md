# Formal Verification

## Lean Workspace

A minimal Lean 4 workspace is prepared under `lean/`.

### Incremental formalization targets (v0.1+)

1. Boolean assignment semantics
2. CNF evaluation
3. SAT witness correctness
4. Small solver properties (e.g. unit propagation soundness)
5. Reduction correctness for SAT↔3-SAT
6. Restricted problem-family theorems

## Status (Genesis v0.1)

- Workspace scaffold present
- No complete proofs yet
- Distinction between tested code and mechanically verified claims is enforced in documentation and experiment records

## Policy

Do not claim a general P vs NP resolution without a complete, independently scrutinized mathematical proof.
