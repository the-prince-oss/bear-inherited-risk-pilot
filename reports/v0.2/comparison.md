# v0.2 Snapshot Collection & Dec 12 vs. Dec 13 Comparison

## Reproducibility Metadata

- **Baseline snapshot (v0.1):** `data/snapshot.json` (collected `2026-12-12T20:09:16Z`)
- **New snapshot (v0.2):** `data/snapshot-2026-12-13.json` (collected `2026-12-13T12:32:58Z`)
- **Python runtime:** Python 3.12.16 (`std-lib` collector)
- **API statuses (Dec 13):** `deps.dev` ok (`16` roots resolved, `8` Go roots skipped), `scorecard` ok (`288` `ok`, `72` `not_found`, `0` `error`), `osv` `ok` (`0` errors)
- **Exact commands:**
  ```bash
  PYTHONPATH=src python3.12 -m bear_pilot collect --roots roots.json --out data/snapshot-2026-12-13.json --workers 8
  PYTHONPATH=src python3.12 -m bear_pilot analyze --snapshot data/snapshot-2026-12-13.json --out-dir reports/v0.2
  ```

---

## Scorecard Lookup Provenance (Dec 13)

| Provenance Category | Count |
|---|---:|
| Case-preserved primary lookup (`ok`, `queried_repo != canonical`, `canonical_fallback=False`) | 0 |
| Lowercase primary lookup (`ok`, `queried_repo == canonical`, `canonical_fallback=False`) | 288 |
| Canonical fallback (`canonical_fallback=True`) | 0 |
| `not_found` (`canonical_fallback=False`) | 72 |
| `error` | 0 |
| **Total unique repositories** | **360** |

### Flagged Repositories: Exact `deps.dev` Raw Casing vs. Scorecard Provenance

| Canonical Repo | `deps.dev` `raw_repo` (Dec 13) | `queried_repo` (Dec 13) | `canonical_fallback` | Score / Date (Dec 12 -> Dec 13) |
|---|---|---|---|---|
| `github.com/microsoft/tslib` | `github.com/microsoft/tslib` | `github.com/microsoft/tslib` | `False` | `5.5` (`2022-08-15`) -> `5.5` (`2022-08-15`) |
| `github.com/qix-/color-convert` | `github.com/qix-/color-convert` | `github.com/qix-/color-convert` | `False` | `4.4` (`2022-08-15`) -> `4.4` (`2022-08-15`) |
| `github.com/linusu/buffer-from` | `github.com/linusu/buffer-from` | `github.com/linusu/buffer-from` | `False` | `4.8` (`2022-08-15`) -> `4.8` (`2022-08-15`) |

> [!WARNING]
> **Stale lowercase Scorecard warning:** `deps.dev` v3 `relatedProjects[].projectKey.id` returned lowercase for all 360 repositories in this snapshot (including `microsoft/tslib`, `qix-/color-convert`, and `linusu/buffer-from`). Because `deps.dev` itself canonicalizes project IDs to lowercase, preserving casing from `deps.dev` alone cannot recover mixed-case GitHub owner/repository names (`Microsoft/tslib`, etc.). Those lowercase Scorecard lookups still return `2022-08-15` cached results and remain flagged here as potentially stale.

---

## Dec 12 vs. Counterfactual vs. Dec 13 Comparison

To separate Scorecard changes from dependency-graph changes, the **Counterfactual** column evaluates the **Dec 12 package graph** against **Dec 13 Scorecard data**.

| Metric | Dec 12 (Baseline) | Counterfactual (Dec 12 Graph + Dec 13 Scorecards) | Dec 13 (Full v0.2) |
|---|---:|---:|---:|
| Resolved roots / skipped | 14 / 10 | 14 / 10 | 16 / 8 |
| Unique package versions | 570 | 570 | 632 |
| Unique GitHub repositories | 321 | 321 | 360 |
| Scored repos / `not_found` / `error` | 265 / 56 / 0 | 265 / 56 / 0 | 288 / 72 / 0 |
| npm package-version coverage | 349/532 (65.6%) | 349/532 (65.6%) | 377/585 (64.4%) |
| PyPI package-version coverage | 34/38 (89.5%) | 34/38 (89.5%) | 39/47 (83.0%) |
| Q1 npm failing share (automatable / capacity) | 35.9% / 63.7% | 35.9% / 63.6% | 35.9% / 63.7% |
| Q1 PyPI failing share (automatable / capacity) | 43.5% / 55.9% | 43.5% / 55.9% | 44.5% / 54.3% |
| Q2 all roots inheriting weak (`< 5.0`) | 10/14 | 10/14 | 11/16 |
| Q2 strong roots (`>= 7.0`) inheriting weak | 5/8 | 5/8 | 5/8 |
| Q2 median weak share of known | 37.1% | 37.1% | 37.1% |
| Q2 weak inheritances without OSV | 251/251 | 251/251 | 289/289 |
| Q3 unique weak package versions (`< 5.0`) | 201 | 201 | 223 |
| OSV-matched package versions | 4/570 | 4/570 | 4/632 |
| Depth `d <= 1` (weak / missing Scorecard) | 27 / 17.4% | 27 / 17.4% | 40 / 24.2% |
| Depth `d <= 3` (weak / missing Scorecard) | 116 / 36.4% | 116 / 36.4% | 148 / 36.4% |
| Depth `full` (weak / missing Scorecard) | 201 / 33.5% | 201 / 33.5% | 223 / 34.7% |

### Threshold Sensitivity (`weak_below = 4.0, 5.0, 6.0`, crates.io excluded)

| Cutoff | Metric | Dec 12 | Counterfactual | Dec 13 |
|---|---|---:|---:|---:|
| `< 4.0` | Unique weak packages | 159 | 159 | 178 |
| `< 4.0` | All roots / strong roots inheriting weak | 9/14 / 5/8 | 9/14 / 5/8 | 10/16 / 5/8 |
| `< 4.0` | Median weak share / weak w/o OSV | 20.8% / 197/197 | 20.8% / 197/197 | 20.8% / 229/229 |
| `< 5.0` | Unique weak packages | 201 | 201 | 223 |
| `< 5.0` | All roots / strong roots inheriting weak | 10/14 / 5/8 | 10/14 / 5/8 | 11/16 / 5/8 |
| `< 5.0` | Median weak share / weak w/o OSV | 37.1% / 251/251 | 37.1% / 251/251 | 37.1% / 289/289 |
| `< 6.0` | Unique weak packages | 247 | 247 | 272 |
| `< 6.0` | All roots / strong roots inheriting weak | 11/14 / 6/8 | 11/14 / 6/8 | 13/16 / 6/8 |
| `< 6.0` | Median weak share / weak w/o OSV | 55.7% / 305/308 | 55.7% / 305/308 | 55.7% / 349/352 |

---

## Causal Attribution: Casing vs. Natural Drift vs. Graph Changes

1. **Casing-related lookup changes:** **0 repositories** changed casing in live collection because `deps.dev` returned lowercase `projectKey.id` for all 360 repositories.
2. **Natural daily Scorecard updates (Dec 12 -> Dec 13):** Only **3** overlapping repositories changed status, score, or date:
   - `github.com/nodejs/undici`: `7.5` (`2026-12-12T02:10:18Z`) -> `7.5` (`2026-12-13T10:17:31Z`)
   - `github.com/numpy/numpy`: `8.8` (`2026-12-12T19:13:46Z`) -> `8.8` (`2026-12-13T11:32:20Z`)
   - `github.com/webpack/webpack`: `7.1` (`2026-12-12T18:53:44Z`) -> `7.2` (`2026-12-13T11:41:27Z`)
   As shown by the **Counterfactual** column, these upstream Scorecard updates leave all coverage, Q2, Q3, threshold-sensitivity, OSV, and depth metrics unchanged (only `q1` npm capacity share shifts by `0.1` percentage points: `63.7% -> 63.6%`).
3. **Dependency graph changes:** Two roots that failed to resolve on Dec 12 (`pypi:fastapi` and `npm:eslint`) resolved on Dec 13 (`pypi:fastapi@0.168.0` and `npm:eslint@10.17.0`), increasing the dataset from `14` to `16` roots (`570 -> 632` package versions, `321 -> 360` unique repositories). Every metric change between the Counterfactual and Dec 13 columns comes from those 2 newly-resolved dependency graphs.
