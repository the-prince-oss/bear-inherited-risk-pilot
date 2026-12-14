# bear-inherited-risk-pilot

Empirical pilot for [OpenSSF WG BEAR](https://github.com/ossf/wg-bear) measuring **inherited supply-chain risk** across transitive dependency graphs:

1. **Q1 — Automatable vs. capacity failures:** Which OpenSSF Scorecard checks fail most across dependency graphs, and what share are single-PR automatable (`SAST`, `Pinned-Dependencies`, `Token-Permissions`, `Signed-Releases`) versus maintainer-capacity (`Code-Review`, `Branch-Protection`, `Fuzzing`, `CII-Best-Practices`, `Maintained`)?
2. **Q2 — Strong roots inheriting weak dependencies:** Do well-scored root packages (Scorecard `>= 7.0`) still inherit weak dependencies (`< 5.0`) — including transitively — even when OSV shows zero advisories?
3. **Q3 — Shared weak dependencies (blast radius):** Which low-scoring dependencies appear across the most root ecosystems/graphs?

## Snapshot Findings (`2026-12-14T04:21:53Z` — v0.4)

From [`data/snapshot-2026-12-14.json`](data/snapshot-2026-12-14.json), [`reports/v0.4/report.md`](reports/v0.4/report.md), and [`data/sboms-2026-12-14/`](data/sboms-2026-12-14/):
- **Resolved graphs:** `16` roots (`8` PyPI, `8` npm), `632` unique package versions, `360` unique GitHub repositories (`360/360` resolved via the GitHub API for canonical casing/transfers; `300` Scorecard `ok`, `60` `not_found`, `0` errors; `osv_status: ok`).
- **Unresolved Go graphs (`meta.skipped_roots`):** All `8` Go modules resolved their default version via `api.deps.dev/v3` package lookup (`HTTP 200`), but each corresponding `GetDependencies` request returned `HTTP 404` (`dependencies not found`). Go transitive graph resolution is therefore unavailable via `deps.dev` `GetDependencies` in this pilot and requires a native Go resolver.
- **Scorecard coverage:** `83.0%` (`39/47`) for PyPI package versions; `68.5%` (`401/585`) for npm (`1` had no GitHub repo, `183` had no Scorecard).
- **Strong roots & OSV blind spot:** `4/7` strong roots (`>= 7.0`) inherit weak dependencies (`< 5.0`), including `1` (`pypi:boto3@1.44.23`, score `7.4`) only transitively; `100.0%` (`300/300` across all roots, `42/42` across strong roots) of weak-dependency inheritances carry `0` OSV advisories. `233` unique weak package versions appear in total (largest blast radius: `npm:debug@4.4.3` at `2.8` and `npm:picocolors@1.1.1` at `3.2`, `5` roots each).

## Historical Baseline (`2026-12-12T20:09:16Z`)

From `roots.json` (24 candidate roots across `pypi`, `npm`, `go`):
- **Resolved graphs:** `14` roots (`7` PyPI, `7` npm), `570` unique package versions, `321` unique GitHub repositories.
- **Unresolved graphs (`meta.skipped_roots`):** `10` roots (`8` Go modules, `pypi:fastapi`, `npm:eslint`) returned no resolved dependency graph from `api.deps.dev/v3` at collection time and are explicitly recorded rather than silently dropped.
- **Scorecard coverage:** `89.5%` (`34/38`) for PyPI package versions; `65.6%` (`349/532`) for npm (`183` had a GitHub repo but no Scorecard). Unknowns are never counted as weak or healthy.

Key results from [`reports/report.md`](reports/report.md):
- **Strong roots still inherit weak dependencies:** `5/8` strong roots (`>= 7.0`) inherit at least one weak dependency (`< 5.0`), and `1` (`pypi:boto3@1.44.23`, score `7.4`) inherits weakness **only transitively**. Among strong npm roots (`3/3`), the median weak share of scored dependencies is **74.0%** (e.g., `npm:express@5.3.0` has a root score of `8.9`, yet inherits `6` weak direct and `14` weak transitive dependencies).
- **OSV advisory blind spot:** `100.0%` (`251/251` across all roots; `74/74` across strong roots) of weak-dependency inheritances carry **0 OSV advisories** — invisible to CVE-only scanners.
- **Automatable vs. capacity split:** On npm (`232` scored repos), `35.9%` of failing check results are automatable (`SAST` `81.7%`, `Pinned-Dependencies` `75.0%`) while `63.7%` reflect capacity (`CII-Best-Practices` `99.1%`, `Fuzzing` `95.7%`, `Branch-Protection` `94.0%`, `Code-Review` `77.6%`). On PyPI (`33` scored repos), `43.5%` are automatable and `55.9%` are capacity.
- **Largest blast-radius weak dependencies:** `npm:picocolors@1.1.1` (score `3.2`, `0` OSV advisories, `5` roots), `npm:debug@4.4.3` (`2.8`, `4` roots), `npm:has-flag@4.0.0` (`3.5`, `3` roots), `npm:supports-color@8.1.1` (`3.7`, `3` roots), `npm:detect-libc@2.1.2` (`3.8`, `3` roots), `npm:caniuse-lite@1.0.30001832` (`4.5`, `3` roots).

## Architecture

- [`src/bear_pilot/clients.py`](src/bear_pilot/clients.py) — Resilient stdlib HTTP client (`Fetcher`) for `api.deps.dev/v3`, `api.securityscorecards.dev`, and `api.osv.dev/v1/querybatch`.
- [`src/bear_pilot/collect.py`](src/bear_pilot/collect.py) — Concurrent snapshot collector recording `meta.skipped_roots` and full graph/scorecard/OSV state.
- [`src/bear_pilot/analyze.py`](src/bear_pilot/analyze.py) — Pure offline analyzer computing coverage, Q1 check breakdown, Q2 root inheritance, and Q3 shared weak dependencies.
- [`src/bear_pilot/report.py`](src/bear_pilot/report.py) — Markdown report renderer ([`reports/report.md`](reports/report.md)).
- [`src/bear_pilot/sbom.py`](src/bear_pilot/sbom.py) — CycloneDX 1.5 SBOM exporter with Package URLs (`pkg:...`) and `dependsOn` graph edges ([`data/sboms/`](data/sboms/)).
- [`src/bear_pilot/cli.py`](src/bear_pilot/cli.py) — `bear-pilot` CLI (`collect`, `analyze`, `sbom`).

## Reproducibility

Zero runtime dependencies (Python `>= 3.10` standard library only).

```bash
# Run unit tests
python3 -m pytest -q

# Re-run offline analysis & CycloneDX 1.5 SBOM export from the committed snapshot
PYTHONPATH=src python3 -m bear_pilot analyze --snapshot data/snapshot.json --out-dir reports
PYTHONPATH=src python3 -m bear_pilot sbom --snapshot data/snapshot.json --out-dir data/sboms

# Collect a fresh live snapshot (requires network access)
PYTHONPATH=src python3 -m bear_pilot collect --roots roots.json --out data/snapshot.json --workers 8
```
