# Experiments

## Acceptance Demonstration

```bash
python -m babelp_np.experiments.demo_sat
```

Produces:

- Determinism check (identical seed → identical nodes/status)
- Brute-force vs DPLL agreement on bounded random 3-SAT
- Strategy comparison (FIRST / DLIS / JW)
- Held-out planted-solution instances
- JSON + CSV artifact export

## Experiment Record Schema

Every trial records **separately**:

| Field | Description |
|-------|-------------|
| `result_status` | Solver-reported status (`SAT` / `UNSAT` / …) |
| `verification.ok` | Whether independent verification succeeded |
| `verification.level` | `verified` \| `cross_checked` \| `unverified` |
| `verification.method` | `witness_check` \| `exhaustive` \| `cross_check` \| `none` |
| `solver_id` / `solver_version` / `solver_config` / `seed` | Full provenance |

An UNSAT result without proof or exhaustive verification remains **visibly unverified** in demonstration output and exported artifacts.

## Reproducibility

See [REPRODUCIBILITY.md](REPRODUCIBILITY.md).
