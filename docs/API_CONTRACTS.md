# API Contracts

All external integration uses explicit, versioned interfaces under `docs/contracts/` (mirrored in `babelp_np.adapters`).

## Common Experiment Contract (v0.1.0)

| Field | Description |
|-------|-------------|
| experiment_id | Stable identifier |
| schema_version | `0.1.0` |
| experiment_type | e.g. `sat_solve` |
| input_artifact | Instance metadata / hash |
| configuration | Solver + generator config |
| random_seed | Integer or null |
| execution_metadata | Timing, hardware |
| result_artifact | Status, stats |
| verification_status | Independent check result |
| provenance | Generator, reduction chain, etc. |

## Adapter Stubs

- **BabelPrime** — factorization / primality results (consume only)
- **Spacetime** — experiment definitions & observables
- **Throne Room** — orchestration manifests (not a runtime dependency)
- **MetaField** — strategy genomes / fitness vectors (future-compatible; no import)

## Shared Rules

- Explicit schema versions
- Typed inputs/outputs
- Deterministic serialization
- No shared mutable state
- No circular dependencies
- Contract tests with local fixtures only
