# Continuous Integration

## Workflow

File: `.github/workflows/ci.yml`

Triggers:

- `push` to `main` or any `feat/**` branch
- `pull_request` targeting `main`

Matrix jobs (Checks API check-run names):

| Check-run name | Python |
|----------------|--------|
| `test (3.10)`  | 3.10   |
| `test (3.11)`  | 3.11   |
| `test (3.12)`  | 3.12   |

Each job runs, in order:

1. Install package with `.[dev]`
2. Basic lint via `python -m compileall -q src`
3. Full pytest suite (`pytest -q --tb=short`)
4. SAT demonstration (`python -m babelp_np.experiments.demo_sat`)
5. Upload `artifacts/` (always, does not mask prior step failure)

Failures are not masked. No step uses `|| true`.

## Checks API vs commit statuses

GitHub Actions publishes **check runs** (Checks API). The combined **commit status**
endpoint may remain empty (`total_count: 0`) even when all Actions jobs succeeded.
Branch protection and rulesets must require the **check-run names** above, not a
legacy status context.

## Required checks on `main` (manual)

As of this writing, `main` is **not** branch-protected in this repository
(`protected: false`). Enforcement is **not** active until an owner configures it.

Recommended Settings path:

1. Repository **Settings → Rules → Rulesets** (preferred) or **Branches → Branch protection rules**
2. Target branch: `main`
3. Enable **Require status checks to pass before merging**
4. Require the exact check-run names:
   - `test (3.10)`
   - `test (3.11)`
   - `test (3.12)`
5. Do **not** require a legacy commit-status context that CI does not publish
6. Optionally enable **Require branches to be up to date before merging**

Until those checks are required, PRs can be merged without green CI even though
the workflow still runs and reports results on the PR Checks tab.
