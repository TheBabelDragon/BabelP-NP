# Browser Lab v0.1

Self-contained static application in `web/` for offline SAT experimentation.

## Architecture

- Vanilla ES modules (no framework bundler required)
- Solver and certificate verification in a **Web Worker**
- Python package remains the **reference** implementation
- Shared vectors: `shared/test_vectors/browser_lab_v01.json`

## Verification boundaries

| Result | Meaning |
|--------|---------|
| SAT + witness check | `verification_level=verified` only after independent witness evaluation |
| UNSAT from solver | Always `unverified` until DRAT/DRUP (or other independent evidence) |
| DRAT/DRUP valid | Certificate verified against the formula actually checked |

## Deployment

`.github/workflows/static.yml` validates Node tests then deploys `web/` to GitHub Pages.

## Limits

- Research-scale DPLL only (not CDCL)
- No LRAT
- Browser memory metrics may be **unavailable** (shown as such, not zero)
- Browser PRNG generators may diverge from Python `random`; parity uses exported vectors
