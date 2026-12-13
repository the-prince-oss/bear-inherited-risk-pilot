# Inherited supply-chain risk pilot: results

Snapshot collected: `2026-12-13T12:32:58Z`. Weak = Scorecard aggregate < 5.0; strong root = Scorecard aggregate >= 7.0. Unknowns are never counted as weak or healthy.

## Coverage (what could be scored)

| ecosystem | package versions | scored | no GitHub repo | no Scorecard | fetch error | scored share |
|---|---|---|---|---|---|---|
| npm | 585 | 377 | 1 | 207 | 0 | 64.4% |
| pypi | 47 | 39 | 0 | 8 | 0 | 83.0% |

## Q1. Which Scorecard checks fail most, and are they fixable with one PR?

### npm (251 scored repositories)

Share of all failing check results: automatable 35.9%, capacity 63.7%, other 0.4%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| Signed-Releases | automatable | 4 | 4 | 100.0% |
| CII-Best-Practices | capacity | 249 | 251 | 99.2% |
| Fuzzing | capacity | 240 | 250 | 96.0% |
| Branch-Protection | capacity | 187 | 200 | 93.5% |
| SAST | automatable | 200 | 242 | 82.6% |
| Code-Review | capacity | 194 | 251 | 77.3% |
| Pinned-Dependencies | automatable | 154 | 205 | 75.1% |
| Maintained | capacity | 180 | 251 | 71.7% |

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
| all_roots | 16 | 11 | 1 | 37.1% | 289/289 (100.0%) |
| strong_roots | 8 | 5 | 1 | 25.0% | 74/74 (100.0%) |
| strong_roots/npm | 3 | 3 | 0 | 74.0% | 69/69 (100.0%) |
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
| npm:express@5.3.0 | 8.9 | 67 | 28 | 39 | 18 | 6 | 14 | 0 |
| npm:webpack@5.113.0 | 7.2 | 61 | 16 | 45 | 11 | 5 | 32 | 0 |
| npm:eslint@10.17.0 | 6.6 | 75 | 30 | 45 | 28 | 14 | 24 | 0 |
| npm:jest@30.5.2 | unknown | 323 | 4 | 319 | 99 | 1 | 151 | 4 |
| npm:axios@1.22.0 | 7.4 | 28 | 3 | 25 | 12 | 1 | 11 | 0 |
| npm:mocha@12.0.3 | 6.2 | 24 | 16 | 8 | 0 | 10 | 4 | 2 |
| npm:next@16.5.1 | 6.2 | 62 | 16 | 46 | 24 | 1 | 4 | 0 |
| npm:vite@8.4.2 | 6.8 | 41 | 7 | 34 | 33 | 1 | 4 | 0 |

## Q3. Shared weak dependencies (largest blast radius)

223 weak package versions in total.

| package version | score | OSV advisories | roots affected | ecosystems |
|---|---|---|---|---|
| npm:debug@4.4.3 | 2.8 | 0 | 5 | npm |
| npm:picocolors@1.1.1 | 3.2 | 0 | 5 | npm |
| npm:has-flag@4.0.0 | 3.5 | 0 | 3 | npm |
| npm:supports-color@8.1.1 | 3.7 | 0 | 3 | npm |
| npm:detect-libc@2.1.2 | 3.8 | 0 | 3 | npm |
| npm:caniuse-lite@1.0.30001832 | 4.5 | 0 | 3 | npm |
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
| all (16) | d<=1 | 154 | 149 | 24.2% | 40 | 40 | 10/16 | 1/16 |
| all (16) | d<=2 | 354 | 330 | 36.4% | 100 | 100 | 10/16 | 1/16 |
| all (16) | d<=3 | 478 | 439 | 36.4% | 148 | 148 | 11/16 | 2/16 |
| all (16) | d<=4 | 631 | 566 | 36.2% | 197 | 197 | 11/16 | 2/16 |
| all (16) | full | 727 | 616 | 34.7% | 223 | 223 | 11/16 | 2/16 |
| npm (8) | d<=1 | 120 | 117 | 24.8% | 37 | 37 | 8/8 | 1/8 |
| npm (8) | d<=2 | 310 | 292 | 38.7% | 95 | 95 | 8/8 | 1/8 |
| npm (8) | d<=3 | 432 | 400 | 38.2% | 143 | 143 | 8/8 | 2/8 |
| npm (8) | d<=4 | 585 | 527 | 37.6% | 192 | 192 | 8/8 | 2/8 |
| npm (8) | full | 681 | 577 | 35.9% | 218 | 218 | 8/8 | 2/8 |
| pypi (8) | d<=1 | 34 | 32 | 21.9% | 3 | 3 | 2/8 | 0/8 |
| pypi (8) | d<=2 | 44 | 38 | 18.4% | 5 | 5 | 2/8 | 0/8 |
| pypi (8) | d<=3 | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |
| pypi (8) | d<=4 | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |
| pypi (8) | full | 46 | 39 | 17.9% | 5 | 5 | 3/8 | 0/8 |

## Threshold sensitivity (weak_below = 4.0, 5.0, 6.0)

Ecosystems in snapshot: npm, pypi. crates.io is not included in this snapshot.

| weak_below | unique weak | all roots w/ weak | all median share | weak w/o OSV | strong roots w/ weak | strong median share |
|---|---|---|---|---|---|---|
| 4.0 | 178 | 10/16 | 20.8% | 229/229 (100.0%) | 5/8 | 20.8% |
| 5.0 | 223 | 11/16 | 37.1% | 289/289 (100.0%) | 5/8 | 25.0% |
| 6.0 | 272 | 13/16 | 55.7% | 349/352 (99.2%) | 6/8 | 46.5% |

Strong roots by ecosystem:

| ecosystem | weak_below | strong roots w/ weak | only via transitive | median weak share | weak w/o OSV |
|---|---|---|---|---|---|
| npm | 4.0 | 3/3 | 1 | 58.0% | 59/59 (100.0%) |
| npm | 5.0 | 3/3 | 0 | 74.0% | 69/69 (100.0%) |
| npm | 6.0 | 3/3 | 0 | 87.5% | 84/84 (100.0%) |
| pypi | 4.0 | 2/5 | 1 | 0.0% | 4/4 (100.0%) |
| pypi | 5.0 | 2/5 | 1 | 0.0% | 5/5 (100.0%) |
| pypi | 6.0 | 3/5 | 0 | 33.3% | 11/11 (100.0%) |
