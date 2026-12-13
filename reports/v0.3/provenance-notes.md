# v0.3 GitHub Identity Resolution & Provenance Notes

## Why GitHub Identity Resolution Was Introduced

In v0.2 (`data/snapshot-2026-12-13.json`), `deps.dev` v3 `relatedProjects[].projectKey.id` returned lowercase GitHub repository identifiers for all 360 unique repositories in the dataset. Because the OpenSSF Scorecard API is case-sensitive and does not follow repository renames or ownership transfers on its own, querying Scorecard with lowercase `deps.dev` identifiers produced missing (`not_found`) or stale (`2022-08-15`) responses for repositories whose canonical GitHub `full_name` uses mixed case or moved to a new owner/name.

In v0.3 (`data/snapshot-2026-12-13-v03.json`), the collector resolves each deduplicated canonical repository once against the authenticated GitHub REST API (`GET /repos/{owner}/{repo}`) before querying Scorecard.

## Methodology & Key Preservation

- **Stable canonical keys:** Lowercase `deps.dev` repository IDs (`github.com/{owner}/{repo}`) remain the canonical keys in `packages[key]["repo"]` and `scorecards[canonical]` for deduplication, historical comparison, and downstream analysis.
- **Separate provenance:** GitHub's returned `full_name` is stored separately alongside `github_api_status`, `identity_relation` (`unchanged`, `casing_only`, `transferred`), `casing_source`, `queried_repo`, and `canonical_fallback`. Original `deps.dev` repository identities are never silently overwritten.
- **Identical underlying dependency graphs:** Both v0.2 (`2026-12-13T12:32:58Z`) and v0.3 (`2026-12-13T13:24:57Z`) cover the exact same **16 resolved roots** (8 npm, 8 PyPI; 8 Go roots skipped), **632 unique package versions**, and **4 OSV-matched package versions**.

## v0.2 vs. v0.3 Identity & Coverage Summary

All **360** unique GitHub repositories in the 16-root dataset resolved cleanly (`github_api_status: "ok"` for `360/360`):

| Metric | v0.2 (deps.dev only) | v0.3 (GitHub API + fallback) | Change |
|---|---:|---:|---:|
| Unique GitHub repositories checked | 360 | 360 | 0 |
| Identity unchanged (`unchanged`) | — | 328 | — |
| Casing-only differences (`casing_only`) | — | 19 | — |
| Transferred / renamed (`transferred`) | — | 13 | — |
| Scored repositories (`status: "ok"`) | 288 | 300 | +12 |
| Missing Scorecards (`status: "not_found"`) | 72 | 60 | -12 |
| npm package-version Scorecard coverage | 377/585 (64.4%) | 401/585 (68.5%) | +24 (+4.1 pp) |
| PyPI package-version Scorecard coverage | 39/47 (83.0%) | 39/47 (83.0%) | 0 |

- **12 previously `not_found` Scorecards recovered:** 10 casing-only (`ChALkeR/safer-buffer`, `dcodeIO/long.js`, `DefinitelyTyped/DefinitelyTyped`, `Raynos/function-bind`, `Richienb/char-regex`, `SimenB/collect-v8-coverage`, `TehShrike/deepmerge`, `TooTallNate/node-agent-base`, `WebReflection/flatted`, `WebReflection/html-escaper`) and 2 transfers (`gozala/events -> browserify/events`, `tootallnate/node-https-proxy-agent -> TooTallNate/proxy-agents`). Eleven of these 12 score below 5.0.
- **2 stale `2022-08-15` entries refreshed via casing:** `qix-/color-convert` -> `Qix-/color-convert` (`4.4 -> 3.3`, `2026-11-30`) and `linusu/buffer-from` -> `LinusU/buffer-from` (`4.8 -> 2.0`, `2026-11-30`).
- **Observed evidence vs. underlying risk:** Increases in counted weak package versions (`223 -> 234` at `< 5.0`) and median weak share (`37.1% -> 38.2%`) reflect improved Scorecard observability over the same 632 package versions, not a change in the underlying packages or an increase in actual supply-chain risk.

## Explicit Canonical Fallbacks (14 Repositories)

When querying Scorecard with GitHub's `full_name` returned `404` (`None`), the collector explicitly retried the lowercase `deps.dev` canonical ID and recorded `canonical_fallback: true` with `primary_queried_repo`:

- **11 `ok` via fallback:** Scorecard had indexed these repositories under their lowercase or pre-transfer names (`facebook/jest`, `facebook/react`, `facebook/watchman`, `inspect-js/hasown`, `kilian/electron-to-chromium`, `npm/wrappy`, `qix-/node-error-ex`, `qix-/node-is-arrayish`, `sindresorhus/mimic-fn`, `sindresorhus/pkg-dir`, `timothygu/generator-function`). Explicit fallback preserved all 11 scores rather than losing existing coverage.
- **3 `not_found` after fallback:** `Kludex/starlette`, `es-shims/es-object-atoms`, and `SuperchupuDev/tinyglobby` returned `404` under both identifiers.

## Limitations

1. **60 `not_found` repositories remain:** Even with verified canonical GitHub identities (`360/360`), 60 repositories have no Scorecard entry in the API (`57` unchanged-casing + `3` after canonical fallback).
2. **Identity resolution is separate from Scorecard freshness:** Resolving the canonical GitHub `full_name` does not guarantee a recent Scorecard run. For example, `github.com/microsoft/tslib` already had lowercase canonical casing on GitHub (`5.5`, `2022-08-15`), and `github.com/dcodeIO/long.js` (`4.0`, `2022-08-15`) remained stale even after casing recovery.
3. **Ecosystem scope:** Only npm and PyPI roots resolved dependency graphs in these snapshots; all 8 Go roots were skipped because `deps.dev` returned no resolved graph, and `crates.io` is not included.
