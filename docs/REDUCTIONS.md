# Reductions

## Interface

```python
Reduction[A, B](
    source_id, dest_id, name, version,
    transform: A → ReductionResult[B],
    witness_map optional,
    poly_time_claim: str,  # formal claim, not measured
)
```

## Provided

- `3SAT→SAT` — trivial embedding
- `SAT→3SAT` — standard clause-splitting with auxiliary variables (linear size)

## Composition

`compose(r1, r2)` yields a typed A→C reduction with nested resource accounts.

## Correctness Obligations

Reductions are tested for YES/NO preservation on concrete instances. Polynomiality is a *claim* documented with the reduction, not inferred from runtime.
