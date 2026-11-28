# Complexity Model

## Distinctions Maintained by BabelP-NP

| Category | Meaning |
|----------|---------|
| Tested implementation | Code that passes unit/integration tests |
| Mechanically verified | Lean (or other) formalization of properties |
| Mathematically proven theorem | Peer-scrutinized proof |
| Empirical observation | Measured runtime, nodes, scaling on finite instances |
| Conjecture | Open claim (e.g. P ≠ NP) |

**No empirical result may automatically become a theorem.**

## Problem Classification Metadata

Each registered problem carries:

- Formal identity (name + version)
- Complexity class label (P, NP, NP-Complete, …) with provenance
- Input / witness schemas
- Decision semantics
- Known reductions (documented, not assumed correct without tests)

## Resource Accounting

Reductions report:

- Operation counts
- New variables / clauses introduced
- Explicit polynomial-degree *claim*

A reduction that finishes quickly on a small benchmark is **not** thereby proven polynomial.
