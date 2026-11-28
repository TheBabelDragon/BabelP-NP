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

See `docs/API_CONTRACTS.md` and `observatory.metrics.ExperimentRecord`.

Every record includes:

- Source revision / solver version
- Instance hash
- Configuration hash (via config dict)
- Random seed
- Hardware/runtime metadata
- Start/end timestamps
- Result + verification status
