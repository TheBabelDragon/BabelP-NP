# BabelP-NP

**Independent computational complexity research laboratory** focused on P vs NP, SAT solving, mathematical reductions, algorithmic scaling, and formal verification.

> This is research infrastructure, **not** a claimed solution to P vs NP.

## Status: Genesis v0.1 (integrity-hardened)

BabelP-NP provides a deterministic, reproducible framework for:

- Registering NP decision problems with formal identities, schemas, and witnesses
- Solving SAT instances with reference (brute-force) and DPLL solvers
- Independently verifying satisfying assignments and (where supported) unsatisfiability
- Defining typed, testable reductions with resource accounting
- Generating adversarial and structured instance distributions
- Measuring empirical scaling while keeping observations separate from proofs
- Exporting reproducible experiment artifacts (JSON/CSV)
- Exposing versioned API contracts for future ecosystem adapters

### Integrity notes (v0.1.1)

- DPLL restores the **complete** assignment state on backtrack (no leakage of unit-propagated or pure-literal assignments across sibling branches).
- UNSAT claims are **never** treated as verified solely because a solver reports UNSAT.
- Verification levels: `verified` | `cross_checked` | `unverified`.
- Solver status and verification status are recorded as distinct fields.

## Quick Start

```bash
# Clone
git clone https://github.com/TheBabelDragon/BabelP-NP.git
cd BabelP-NP
git checkout feat/babelp-np-genesis-v0.1

# Install (Python 3.10+)
pip install -e ".[dev]"

# Run the acceptance demonstration
python -m babelp_np.experiments.demo_sat

# Run tests
pytest -q
```

## Core Principles

1. **Never report SAT without a verifiable witness.**
2. **Never treat an UNSAT claim as proven without an independent certificate or bounded exhaustive check.**
3. **Empirical observations are not theorems.**
4. **Reductions must preserve YES/NO answers and be resource-accounted.**
5. **All experiments are reproducible from recorded provenance.**
6. **No circular ecosystem dependencies.**

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md) — Module inventory and design
- [docs/COMPLEXITY_MODEL.md](docs/COMPLEXITY_MODEL.md)
- [docs/SAT_ENGINE.md](docs/SAT_ENGINE.md)
- [docs/REDUCTIONS.md](docs/REDUCTIONS.md)
- [docs/FORMAL_VERIFICATION.md](docs/FORMAL_VERIFICATION.md)
- [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md)
- [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md)
- [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md)

## License

MIT
