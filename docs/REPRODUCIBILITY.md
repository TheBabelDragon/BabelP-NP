# Reproducibility

## Guarantees

Given the same:

- Source revision
- Solver version + configuration
- Instance (hash)
- Random seed

the deterministic solvers (`first`, `dlis`, `jw`) produce identical search statistics and results.

## Artifact Export

- JSON (full `ExperimentRecord`)
- CSV (summary columns)

## Checkpoint / Resume

Scaffolded for long-running experiments (v0.2 target). Resumed execution must preserve recorded provenance and must not silently alter solver semantics.

## What is *not* claimed

Identical wall-clock time across machines, or that empirical hardness implies asymptotic lower bounds.
