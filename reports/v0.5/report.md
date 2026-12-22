# Inherited supply-chain risk pilot: results

Snapshot collected: `2026-12-22T08:15:21Z`. Weak = Scorecard aggregate < 5.0; strong root = Scorecard aggregate >= 7.0. Unknowns are never counted as weak or healthy.

## Coverage (what could be scored)

| ecosystem | package versions | scored | no GitHub repo | no Scorecard | fetch error | scored share |
|---|---|---|---|---|---|---|
| npm | 455 | 309 | 1 | 145 | 0 | 67.9% |
| pypi | 35 | 32 | 0 | 3 | 0 | 91.4% |

## Q1. Which Scorecard checks fail most, and are they fixable with one PR?

### npm (225 scored repositories)

Share of all failing check results: automatable 35.5%, capacity 64.1%, other 0.4%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| Signed-Releases | automatable | 1 | 1 | 100.0% |
| CII-Best-Practices | capacity | 224 | 225 | 99.6% |
| Fuzzing | capacity | 221 | 225 | 98.2% |
| Branch-Protection | capacity | 173 | 180 | 96.1% |
| SAST | automatable | 179 | 221 | 81.0% |
| Pinned-Dependencies | automatable | 147 | 184 | 79.9% |
| Code-Review | capacity | 174 | 225 | 77.3% |
| Maintained | capacity | 168 | 225 | 74.7% |

### pypi (31 scored repositories)

Share of all failing check results: automatable 47.2%, capacity 52.1%, other 0.7%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| CII-Best-Practices | capacity | 28 | 31 | 90.3% |
| Branch-Protection | capacity | 13 | 15 | 86.7% |
| SAST | automatable | 18 | 31 | 58.1% |
| Signed-Releases | automatable | 9 | 16 | 56.2% |
| Pinned-Dependencies | automatable | 16 | 30 | 53.3% |
| Token-Permissions | automatable | 16 | 30 | 53.3% |
| Code-Review | capacity | 16 | 31 | 51.6% |
| Fuzzing | capacity | 13 | 31 | 41.9% |

## Q2. Do well-scored roots inherit weak dependencies?

| group | roots | inherit >=1 weak dep | only via transitive | median weak share (of scored deps) | weak deps with no OSV advisory |
|---|---|---|---|---|---|
| all_roots | 12 | 7 | 0 | 36.3% | 241/241 (100.0%) |
| strong_roots | 6 | 3 | 0 | 16.7% | 36/36 (100.0%) |
| strong_roots/npm | 2 | 2 | 0 | 57.1% | 32/32 (100.0%) |
| strong_roots/pypi | 4 | 1 | 0 | 0.0% | 4/4 (100.0%) |

Per root:

| root | root score | deps | direct | transitive | unknown | weak direct | weak transitive | with advisory |
|---|---|---|---|---|---|---|---|---|
| pypi:requests@2.34.2 | 7.7 | 4 | 4 | 0 | 0 | 0 | 0 | 0 |
| pypi:flask@3.1.3 | 7.1 | 6 | 6 | 0 | 1 | 0 | 0 | 0 |
| pypi:django@6.1.4 | 6.8 | 2 | 2 | 0 | 0 | 1 | 0 | 0 |
| pypi:pandas@3.1.2 | 7.9 | 3 | 2 | 1 | 0 | 0 | 0 | 0 |
| pypi:sqlalchemy@2.1.10 | 5.2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| pypi:celery@5.7.0 | 7.1 | 14 | 9 | 5 | 2 | 2 | 2 | 0 |
| pypi:bottle@0.13.5 | 4.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| npm:express@5.3.0 | 8.9 | 67 | 28 | 39 | 16 | 6 | 14 | 0 |
| npm:eslint@10.17.0 | 6.6 | 75 | 30 | 45 | 29 | 14 | 24 | 0 |
| npm:jest@30.5.2 | unknown | 323 | 4 | 319 | 98 | 1 | 151 | 4 |
| npm:axios@1.22.0 | 7.4 | 28 | 3 | 25 | 12 | 1 | 11 | 0 |
| npm:mocha@12.0.3 | 6.2 | 24 | 16 | 8 | 0 | 10 | 4 | 2 |
| npm:dotenv@18.0.10 | 4.7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| npm:chalk@6.0.1 | 4.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| npm:debug@4.4.3 | 2.8 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| npm:uuid@14.0.3 | 4.2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Q3. Shared weak dependencies (largest blast radius)

195 weak package versions in total.

| package version | score | OSV advisories | roots affected | ecosystems |
|---|---|---|---|---|
| npm:debug@4.4.3 | 2.8 | 0 | 5 | npm |
| npm:imurmurhash@0.1.4 | 2.0 | 0 | 2 | npm |
| npm:fast-json-stable-stringify@2.1.0 | 2.2 | 0 | 2 | npm |
| npm:is-extglob@2.1.1 | 3.0 | 0 | 2 | npm |
| npm:generator-function@2.0.1 | 3.1 | 0 | 2 | npm |
| npm:shebang-command@2.0.0 | 3.1 | 0 | 2 | npm |
| npm:picocolors@1.1.1 | 3.2 | 0 | 2 | npm |
| npm:minipass@7.1.3 | 3.4 | 0 | 2 | npm |
| npm:has-flag@4.0.0 | 3.5 | 0 | 2 | npm |
| npm:shebang-regex@3.0.0 | 3.5 | 0 | 2 | npm |

By source repository:

| repository | score | package versions | roots affected | ecosystems |
|---|---|---|---|---|
| github.com/debug-js/debug | 2.8 | 1 | 5 | npm |
| github.com/jensyt/imurmurhash-js | 2.0 | 1 | 2 | npm |
| github.com/epoberezkin/fast-json-stable-stringify | 2.2 | 1 | 2 | npm |
| github.com/jonschlinkert/is-extglob | 3.0 | 1 | 2 | npm |
| github.com/kevva/shebang-command | 3.1 | 1 | 2 | npm |
| github.com/timothygu/generator-function | 3.1 | 1 | 2 | npm |
| github.com/alexeyraspopov/picocolors | 3.2 | 1 | 2 | npm |
| github.com/isaacs/minipass | 3.4 | 1 | 2 | npm |
| github.com/sindresorhus/has-flag | 3.5 | 1 | 2 | npm |
| github.com/sindresorhus/shebang-regex | 3.5 | 1 | 2 | npm |

## Depth stratification (how truncation shifts risk)

| scope | cutoff | paths | unique deps | missing Scorecard | unique weak | weak w/o OSV | roots w/ weak | roots w/ OSV |
|---|---|---|---|---|---|---|---|---|
| all (16) | d<=1 | 106 | 102 | 21.6% | 33 | 33 | 7/16 | 1/16 |
| all (16) | d<=2 | 203 | 193 | 29.0% | 75 | 75 | 7/16 | 1/16 |
| all (16) | d<=3 | 309 | 294 | 32.0% | 118 | 118 | 7/16 | 2/16 |
| all (16) | d<=4 | 455 | 420 | 32.9% | 167 | 167 | 7/16 | 2/16 |
| all (16) | full | 548 | 475 | 31.2% | 195 | 195 | 7/16 | 2/16 |
| npm (9) | d<=1 | 82 | 79 | 24.1% | 30 | 30 | 5/9 | 1/9 |
| npm (9) | d<=2 | 174 | 166 | 31.9% | 70 | 70 | 5/9 | 1/9 |
| npm (9) | d<=3 | 279 | 266 | 34.2% | 113 | 113 | 5/9 | 2/9 |
| npm (9) | d<=4 | 425 | 392 | 34.4% | 162 | 162 | 5/9 | 2/9 |
| npm (9) | full | 518 | 447 | 32.4% | 190 | 190 | 5/9 | 2/9 |
| pypi (7) | d<=1 | 24 | 23 | 13.0% | 3 | 3 | 2/7 | 0/7 |
| pypi (7) | d<=2 | 29 | 27 | 11.1% | 5 | 5 | 2/7 | 0/7 |
| pypi (7) | d<=3 | 30 | 28 | 10.7% | 5 | 5 | 2/7 | 0/7 |
| pypi (7) | d<=4 | 30 | 28 | 10.7% | 5 | 5 | 2/7 | 0/7 |
| pypi (7) | full | 30 | 28 | 10.7% | 5 | 5 | 2/7 | 0/7 |

## Threshold sensitivity (weak_below = 4.0, 5.0, 6.0)

Ecosystems in snapshot: npm, pypi. crates.io is not included in this snapshot.

| weak_below | unique weak | all roots w/ weak | all median share | weak w/o OSV | strong roots w/ weak | strong median share |
|---|---|---|---|---|---|---|
| 4.0 | 152 | 6/12 | 12.5% | 187/187 (100.0%) | 3/6 | 12.5% |
| 5.0 | 195 | 7/12 | 36.3% | 241/241 (100.0%) | 3/6 | 16.7% |
| 6.0 | 234 | 9/12 | 68.5% | 289/292 (99.0%) | 4/6 | 46.5% |

Strong roots by ecosystem:

| ecosystem | weak_below | strong roots w/ weak | only via transitive | median weak share | weak w/o OSV |
|---|---|---|---|---|---|
| npm | 4.0 | 2/2 | 1 | 53.0% | 30/30 (100.0%) |
| npm | 5.0 | 2/2 | 0 | 57.1% | 32/32 (100.0%) |
| npm | 6.0 | 2/2 | 0 | 70.2% | 41/41 (100.0%) |
| pypi | 4.0 | 1/4 | 0 | 0.0% | 3/3 (100.0%) |
| pypi | 5.0 | 1/4 | 0 | 0.0% | 4/4 (100.0%) |
| pypi | 6.0 | 2/4 | 0 | 20.0% | 9/9 (100.0%) |

## Baseline & tree-size comparison (WG BEAR #69)

Root Scorecard tiers side by side (16-root exploratory sample; deep splits are small-n):

| root tier | roots | inherit >=1 weak | median deps | weak / scored deps | median root weak share |
|---|---|---|---|---|---|
| 7+ | 6 | 3/6 (50.0%) | 10.0 | 36/91 (39.6%) | 16.7% |
| 5 to <7 | 4 | 3/4 (75.0%) | 13.0 | 53/73 (72.6%) | 54.2% |
| <5 | 5 | 0/1 (0.0%) | 0 | 0/1 (0.0%) | 0.0% |
| unknown | 1 | 1/1 (100.0%) | 323 | 152/225 (67.6%) | 67.6% |

By tree size (`<=15` vs `>15` deps):

| tree size | root tier | roots | inherit >=1 weak | median deps | weak / scored deps |
|---|---|---|---|---|---|
| <=15 deps | 7+ | 4 | 1/4 | 5.0 | 4/24 (16.7%) |
| <=15 deps | 5 to <7 | 2 | 1/2 | 1.5 | 1/3 (33.3%) |
| <=15 deps | <5 | 5 | 0/1 | 0 | 0/1 (0.0%) |
| >15 deps | 7+ | 2 | 2/2 | 47.5 | 32/67 (47.8%) |
| >15 deps | 5 to <7 | 2 | 2/2 | 49.5 | 52/70 (74.3%) |
| >15 deps | unknown | 1 | 1/1 | 323 | 152/225 (67.6%) |
