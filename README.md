# BabelP-NP

**Independent computational complexity research laboratory** focused on P vs NP, SAT solving, mathematical reductions, algorithmic scaling, and formal verification.

> This is research infrastructure, **not** a claimed solution to P vs NP.

**[Launch Browser Lab](https://thebabeldragon.github.io/BabelP-NP/)** — live GitHub Pages deployment of the static SAT research workbench.

## Status: Genesis v0.2 — Proof-Carrying SAT

BabelP-NP is a proof-carrying computational experimentation platform:

- Registering NP decision problems with formal identities, schemas, and witnesses
- Solving SAT instances with reference (brute-force) and DPLL solvers
- Independently verifying satisfying assignments
- **Independent DRAT certificate checking** for UNSAT (generation ≠ verification)
- Defining typed, testable reductions with resource accounting
- Generating adversarial, planted, structured, phase-transition, and hard-UNSAT families
- Measuring empirical scaling (nodes, decisions, conflicts, propagations, runtime, memory, certificate cost)
- Immutable experiment manifests, checkpoint/resume, content-addressed artifacts
- Lean 4 workspace scaffold prepared for incremental formalization (no complete proofs claimed in this release)
- Exporting reproducible experiment artifacts (JSON)
- Versioned API contracts for future ecosystem adapters

### Integrity notes (v0.2)

- DPLL restores the **complete** assignment state on backtrack.
- UNSAT claims are **never** treated as verified solely because a solver reports UNSAT.
- Verification levels: `verified` | `cross_checked` | `unverified`.
- Certificate verification is independent of any solver in this repository.
- Solver status and verification status are recorded as distinct fields.
- Empirical measurements are never promoted to mathematical complexity claims.

## Quick Start

```bash
git clone https://github.com/TheBabelDragon/BabelP-NP.git
cd BabelP-NP
pip install -e ".[dev]"
python -m babelp_np.experiments.demo_sat
pytest -q
```

Lean (optional):

```bash
cd lean && lake build
```

## Browser Lab (v0.1)

Static SAT research workbench under [`web/`](web/):

- DIMACS CNF edit/import/export
- Browser DPLL (Web Worker, cancellable, resource limits)
- Independent DRAT/DRUP certificate checking
- Deterministic generators and session experiment manifests

Python remains the reference implementation. Shared parity vectors live in
`shared/test_vectors/`. Browser unit tests: `node web/tests/run_node_tests.mjs`.

Deployed via GitHub Pages from `web/` on pushes to `main` (see `.github/workflows/static.yml`).

**Live deployment:** [https://thebabeldragon.github.io/BabelP-NP/](https://thebabeldragon.github.io/BabelP-NP/)

See [docs/BROWSER_LAB.md](docs/BROWSER_LAB.md).

## Core Principles

1. **Never report SAT without a verifiable witness.**
2. **Never treat an UNSAT claim as proven without an independent certificate or bounded exhaustive check.**
3. **Empirical observations are not theorems.**
4. **Reductions must preserve YES/NO answers and be resource-accounted.**
5. **All experiments are reproducible from recorded provenance.**
6. **No circular ecosystem dependencies.**

## Documentation

- [ARCHITECTURE.md](ARCHITECTURE.md)
- [docs/COMPLEXITY_MODEL.md](docs/COMPLEXITY_MODEL.md)
- [docs/SAT_ENGINE.md](docs/SAT_ENGINE.md)
- [docs/FORMAL_VERIFICATION.md](docs/FORMAL_VERIFICATION.md)
- [docs/EXPERIMENTS.md](docs/EXPERIMENTS.md)
- [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md)
- [docs/REDUCTIONS.md](docs/REDUCTIONS.md)
- [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md)
- [docs/BROWSER_LAB.md](docs/BROWSER_LAB.md)
- [docs/CI.md](docs/CI.md)

## License

MIT
