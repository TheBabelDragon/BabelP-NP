# Architecture — BabelP-NP Genesis v0.1

## Design Goals

- Deterministic CPU reference implementations
- Clear separation of solver, verifier, reduction, and measurement
- Reproducible experiment artifacts
- Versioned, dependency-free API contracts for future ecosystem adapters
- No claimed resolution of P vs NP

## Module Inventory

```
src/babelp_np/
├── problems/          # Problem Registry
│   ├── registry.py    # Identities, schemas, complexity metadata
│   ├── sat.py         # SAT / 3-SAT
│   ├── graph_coloring.py
│   ├── clique.py
│   └── subset_sum.py
├── sat/               # SAT Engine
│   ├── formula.py
│   ├── dimacs.py
│   └── solvers/
│       ├── base.py
│       ├── brute_force.py
│       └── dpll.py
├── verification/      # Independent Verification Engine
│   └── verifier.py
├── reductions/        # Typed Reduction Engine
│   ├── base.py
│   └── sat_reductions.py
├── foundry/           # Adversarial Instance Foundry
│   └── generators.py
├── observatory/       # Complexity Observatory
│   └── metrics.py
├── experiments/       # Runners & acceptance demo
│   └── demo_sat.py
└── adapters/          # Ecosystem API contracts
    └── contracts.py
```

## Key Invariants

1. Solver never returns SAT without an assignment.
2. Verifier is independent of solver implementation.
3. Reductions carry explicit resource accounts and poly-time *claims* (not inferred from wall-clock).
4. Experiments record full provenance (seed, hashes, hardware, versions).
5. Empirical scaling is never promoted to a theorem automatically.

## Optional Acceleration

All core paths are pure Python / CPU. Future optional backends (Numba, CUDA, etc.) must remain optional and must not change default semantics.
