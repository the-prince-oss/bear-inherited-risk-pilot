# Inherited supply-chain risk pilot: results

Snapshot collected: `2026-12-14T04:21:53Z`. Weak = Scorecard aggregate < 5.0; strong root = Scorecard aggregate >= 7.0. Unknowns are never counted as weak or healthy.

## Coverage (what could be scored)

| ecosystem | package versions | scored | no GitHub repo | no Scorecard | fetch error | scored share |
|---|---|---|---|---|---|---|
| npm | 585 | 401 | 1 | 183 | 0 | 68.5% |
| pypi | 47 | 39 | 0 | 8 | 0 | 83.0% |

## Q1. Which Scorecard checks fail most, and are they fixable with one PR?

### npm (263 scored repositories)

Share of all failing check results: automatable 35.9%, capacity 63.7%, other 0.4%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| Signed-Releases | automatable | 4 | 4 | 100.0% |
| CII-Best-Practices | capacity | 261 | 263 | 99.2% |
| Fuzzing | capacity | 252 | 262 | 96.2% |
| Branch-Protection | capacity | 197 | 210 | 93.8% |
| SAST | automatable | 212 | 255 | 83.1% |
| Code-Review | capacity | 206 | 263 | 78.3% |
| Pinned-Dependencies | automatable | 159 | 211 | 75.4% |
| Maintained | capacity | 188 | 263 | 71.5% |

### pypi (37 scored repositories)

Share of all failing check results: automatable 44.5%, capacity 54.3%, other 1.2%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| CII-Best-Practices | capacity | 33 | 37 | 89.2% |
| Branch-Protection | capacity | 14 | 21 | 66.7% |
| Code-Review | capacity | 20 | 37 | 54.0% |
| Signed-Releases | automatable | 8 | 15 | 53.3% |
| SAST | automatable | 19 | 37 | 51.3% |
| Token-Permissions | automatable | 18 | 36 | 50.0% |
| Pinned-Dependencies | automatable | 17 | 36 | 47.2% |
| Fuzzing | capacity | 16 | 37 | 43.2% |

## Q2. Do well-scored roots inherit weak dependencies?

| group | roots | inherit >=1 weak dep | only via transitive | median weak share (of scored deps) | weak deps with no OSV advisory |
|---|---|---|---|---|---|
| all_roots | 16 | 11 | 1 | 38.2% | 300/300 (100.0%) |
| strong_roots | 7 | 4 | 1 | 16.7% | 42/42 (100.0%) |
| strong_roots/npm | 2 | 2 | 0 | 61.0% | 37/37 (100.0%) |
| strong_roots/pypi | 5 | 2 | 1 | 0.0% | 5/5 (100.0%) |

Per root:

| root | root score | deps | direct | transitive | unknown | weak direct | weak transitive | with advisory |
|---|---|---|---|---|---|---|---|---|
| pypi:requests@2.34.2 | 7.7 | 4 | 4 | 0 | 1 | 0 | 0 | 0 |
| pypi:flask@3.1.3 | 7.1 | 6 | 6 | 0 | 1 | 0 | 0 | 0 |
| pypi:django@6.1.4 | 6.5 | 2 | 2 | 0 | 0 | 1 | 0 | 0 |
| pypi:fastapi@0.168.0 | unknown | 10 | 7 | 3 | 3 | 0 | 0 | 0 |
| pypi:pandas@3.1.2 | 7.5 | 3 | 2 | 1 | 0 | 0 | 0 | 0 |
| pypi:sqlalchemy@2.1.10 | 5.2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| pypi:celery@5.7.0 | 7.1 | 14 | 9 | 5 | 2 | 2 | 2 | 0 |
| pypi:boto3@1.44.23 | 7.4 | 6 | 3 | 3 | 0 | 0 | 1 | 0 |
| npm:express@5.3.0 | 8.9 | 67 | 28 | 39 | 16 | 6 | 16 | 0 |
| npm:webpack@5.113.0 | 6.9 | 61 | 16 | 45 | 6 | 6 | 33 | 0 |
| npm:eslint@10.17.0 | 6.6 | 75 | 30 | 45 | 25 | 14 | 25 | 0 |
| npm:jest@30.5.2 | unknown | 323 | 4 | 319 | 84 | 1 | 154 | 4 |
| npm:axios@1.22.0 | 7.4 | 28 | 3 | 25 | 9 | 2 | 13 | 0 |
| npm:mocha@12.0.3 | 6.2 | 24 | 16 | 8 | 0 | 10 | 4 | 2 |
| npm:next@16.5.1 | 6.2 | 62 | 16 | 46 | 24 | 1 | 4 | 0 |
| npm:vite@8.4.2 | 6.8 | 41 | 7 | 34 | 33 | 1 | 4 | 0 |

## Q3. Shared weak dependencies (largest blast radius)

233 weak package versions in total.

| package version | score | OSV advisories | roots affected | ecosystems |
|---|---|---|---|---|
| npm:debug@4.4.3 | 2.8 | 0 | 5 | npm |
| npm:picocolors@1.1.1 | 3.2 | 0 | 5 | npm |
| npm:has-flag@4.0.0 | 3.5 | 0 | 3 | npm |
| npm:supports-color@8.1.1 | 3.7 | 0 | 3 | npm |
| npm:detect-libc@2.1.2 | 3.8 | 0 | 3 | npm |
| npm:caniuse-lite@1.0.30001833 | 4.5 | 0 | 3 | npm |
| npm:imurmurhash@0.1.4 | 2.0 | 0 | 2 | npm |
| npm:fast-json-stable-stringify@2.1.0 | 2.2 | 0 | 2 | npm |
| npm:fast-deep-equal@3.1.3 | 2.3 | 0 | 2 | npm |
| npm:merge-stream@2.0.0 | 2.5 | 0 | 2 | npm |

By source repository:

| repository | score | package versions | roots affected | ecosystems |
|---|---|---|---|---|
| github.com/debug-js/debug | 2.8 | 1 | 5 | npm |
| github.com/alexeyraspopov/picocolors | 3.2 | 1 | 5 | npm |
| github.com/sindresorhus/has-flag | 3.5 | 1 | 3 | npm |
| github.com/chalk/supports-color | 3.7 | 2 | 3 | npm |
| github.com/lovell/detect-libc | 3.8 | 1 | 3 | npm |
| github.com/browserslist/caniuse-lite | 4.5 | 1 | 3 | npm |
| github.com/jensyt/imurmurhash-js | 2.0 | 1 | 2 | npm |
| github.com/epoberezkin/fast-json-stable-stringify | 2.2 | 1 | 2 | npm |
| github.com/epoberezkin/fast-deep-equal | 2.3 | 1 | 2 | npm |
| github.com/grncdr/merge-stream | 2.5 | 1 | 2 | npm |

## Depth stratification (how truncation shifts risk)

| scope | cutoff | paths | unique deps | missing Scorecard | unique weak | weak w/o OSV | roots w/ weak | roots w/ OSV |
|---|---|---|---|---|---|---|---|---|
| all (16) | d<=1 | 154 | 149 | 21.5% | 42 | 42 | 10/16 | 1/16 |
| all (16) | d<=2 | 354 | 330 | 33.6% | 103 | 103 | 10/16 | 1/16 |
| all (16) | d<=3 | 478 | 439 | 32.4% | 157 | 157 | 11/16 | 2/16 |
| all (16) | d<=4 | 631 | 566 | 32.5% | 208 | 208 | 11/16 | 2/16 |
| all (16) | full | 727 | 616 | 30.8% | 233 | 233 | 11/16 | 2/16 |
| npm (8) | d<=1 | 120 | 117 | 21.4% | 39 | 39 | 8/8 | 1/8 |
| npm (8) | d<=2 | 310 | 292 | 35.6% | 98 | 98 | 8/8 | 1/8 |
| npm (8) | d<=3 | 432 | 400 | 33.8% | 152 | 152 | 8/8 | 2/8 |
| npm (8) | d<=4 | 585 | 527 | 33.6% | 203 | 203 | 8/8 | 2/8 |
| npm (8) | full | 681 | 577 | 31.7% | 228 | 228 | 8/8 | 2/8 |
| pypi (8) | d<=1 | 34 | 32 | 21.9% | 3 | 3 | 2/8 | 0/8 |
| pypi (8) | d<=2 | 44 | 38 | 18.4% | 5 | 5 | 2/8 | 0/8 |
| pypi (8) | d<=3 | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |
| pypi (8) | d<=4 | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |
| pypi (8) | full | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |

## Threshold sensitivity (weak_below = 4.0, 5.0, 6.0)

Ecosystems in snapshot: npm, pypi. crates.io is not included in this snapshot.

| weak_below | unique weak | all roots w/ weak | all median share | weak w/o OSV | strong roots w/ weak | strong median share |
|---|---|---|---|---|---|---|
| 4.0 | 188 | 10/16 | 20.8% | 239/239 (100.0%) | 4/7 | 16.7% |
| 5.0 | 233 | 11/16 | 38.2% | 300/300 (100.0%) | 4/7 | 16.7% |
| 6.0 | 283 | 13/16 | 56.6% | 361/364 (99.2%) | 5/7 | 40.0% |

Strong roots by ecosystem:

| ecosystem | weak_below | strong roots w/ weak | only via transitive | median weak share | weak w/o OSV |
|---|---|---|---|---|---|
| npm | 4.0 | 2/2 | 0 | 53.8% | 33/33 (100.0%) |
| npm | 5.0 | 2/2 | 0 | 61.0% | 37/37 (100.0%) |
| npm | 6.0 | 2/2 | 0 | 72.2% | 45/45 (100.0%) |
| pypi | 4.0 | 2/5 | 1 | 0.0% | 4/4 (100.0%) |
| pypi | 5.0 | 2/5 | 1 | 0.0% | 5/5 (100.0%) |
| pypi | 6.0 | 3/5 | 0 | 33.3% | 11/11 (100.0%) |

## Baseline & tree-size comparison (WG BEAR #69)

Root Scorecard tiers side by side (16-root exploratory sample; deep splits are small-n):

| root tier | roots | inherit >=1 weak | median deps | weak / scored deps | median root weak share |
|---|---|---|---|---|---|
| 7+ | 7 | 4/7 (57.1%) | 6 | 42/99 (42.4%) | 16.7% |
| 5 to <7 | 7 | 6/7 (85.7%) | 41 | 103/178 (57.9%) | 58.3% |
| <5 | 0 | 0/0 | n/a | 0/0 | n/a |
| unknown | 2 | 1/2 (50.0%) | 166.5 | 155/246 (63.0%) | 32.4% |

By tree size (`<=15` vs `>15` deps):

| tree size | root tier | roots | inherit >=1 weak | median deps | weak / scored deps |
|---|---|---|---|---|---|
| <=15 deps | 7+ | 5 | 2/5 | 6 | 5/29 (17.2%) |
| <=15 deps | 5 to <7 | 2 | 1/2 | 1.5 | 1/3 (33.3%) |
| <=15 deps | unknown | 1 | 0/1 | 10 | 0/7 (0.0%) |
| >15 deps | 7+ | 2 | 2/2 | 47.5 | 37/70 (52.9%) |
| >15 deps | 5 to <7 | 5 | 5/5 | 61 | 102/175 (58.3%) |
| >15 deps | unknown | 1 | 1/1 | 323 | 155/239 (64.8%) |
