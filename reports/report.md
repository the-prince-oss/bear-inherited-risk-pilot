# Inherited supply-chain risk pilot: results

Snapshot collected: `2026-12-12T20:09:16Z`. Weak = Scorecard aggregate < 5.0; strong root = Scorecard aggregate >= 7.0. Unknowns are never counted as weak or healthy.

## Coverage (what could be scored)

| ecosystem | package versions | scored | no GitHub repo | no Scorecard | fetch error | scored share |
|---|---|---|---|---|---|---|
| npm | 532 | 349 | 0 | 183 | 0 | 65.6% |
| pypi | 38 | 34 | 0 | 4 | 0 | 89.5% |

## Q1. Which Scorecard checks fail most, and are they fixable with one PR?

### npm (232 scored repositories)

Share of all failing check results: automatable 35.9%, capacity 63.7%, other 0.5%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| Signed-Releases | automatable | 4 | 4 | 100.0% |
| CII-Best-Practices | capacity | 230 | 232 | 99.1% |
| Fuzzing | capacity | 221 | 231 | 95.7% |
| Branch-Protection | capacity | 171 | 182 | 94.0% |
| SAST | automatable | 183 | 224 | 81.7% |
| Code-Review | capacity | 180 | 232 | 77.6% |
| Pinned-Dependencies | automatable | 147 | 196 | 75.0% |
| Maintained | capacity | 165 | 232 | 71.1% |

### pypi (33 scored repositories)

Share of all failing check results: automatable 43.5%, capacity 55.9%, other 0.7%

| check | kind | failing repos | evaluated | fail rate |
|---|---|---|---|---|
| CII-Best-Practices | capacity | 30 | 33 | 90.9% |
| Branch-Protection | capacity | 12 | 17 | 70.6% |
| Code-Review | capacity | 20 | 33 | 60.6% |
| Signed-Releases | automatable | 8 | 15 | 53.3% |
| SAST | automatable | 16 | 33 | 48.5% |
| Pinned-Dependencies | automatable | 15 | 32 | 46.9% |
| Token-Permissions | automatable | 15 | 32 | 46.9% |
| Fuzzing | capacity | 13 | 33 | 39.4% |

## Q2. Do well-scored roots inherit weak dependencies?

| group | roots | inherit >=1 weak dep | only via transitive | median weak share (of scored deps) | weak deps with no OSV advisory |
|---|---|---|---|---|---|
| all_roots | 14 | 10 | 1 | 37.1% | 251/251 (100.0%) |
| strong_roots | 8 | 5 | 1 | 25.0% | 74/74 (100.0%) |
| strong_roots/npm | 3 | 3 | 0 | 74.0% | 69/69 (100.0%) |
| strong_roots/pypi | 5 | 2 | 1 | 0.0% | 5/5 (100.0%) |

Per root:

| root | root score | deps | direct | transitive | unknown | weak direct | weak transitive | with advisory |
|---|---|---|---|---|---|---|---|---|
| pypi:requests@2.34.2 | 7.7 | 4 | 4 | 0 | 1 | 0 | 0 | 0 |
| pypi:flask@3.1.3 | 7.1 | 6 | 6 | 0 | 1 | 0 | 0 | 0 |
| pypi:django@6.1.4 | 6.5 | 2 | 2 | 0 | 0 | 1 | 0 | 0 |
| pypi:pandas@3.1.2 | 7.5 | 3 | 2 | 1 | 0 | 0 | 0 | 0 |
| pypi:sqlalchemy@2.1.10 | 5.2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| pypi:celery@5.7.0 | 7.1 | 14 | 9 | 5 | 2 | 2 | 2 | 0 |
| pypi:boto3@1.44.23 | 7.4 | 6 | 3 | 3 | 0 | 0 | 1 | 0 |
| npm:express@5.3.0 | 8.9 | 67 | 28 | 39 | 18 | 6 | 14 | 0 |
| npm:webpack@5.113.0 | 7.1 | 61 | 16 | 45 | 11 | 5 | 32 | 0 |
| npm:jest@30.5.2 | unknown | 323 | 4 | 319 | 99 | 1 | 151 | 4 |
| npm:axios@1.22.0 | 7.4 | 28 | 3 | 25 | 12 | 1 | 11 | 0 |
| npm:mocha@12.0.3 | 6.2 | 24 | 16 | 8 | 0 | 10 | 4 | 2 |
| npm:next@16.5.1 | 6.2 | 62 | 16 | 46 | 24 | 1 | 4 | 0 |
| npm:vite@8.4.2 | 6.8 | 41 | 7 | 34 | 33 | 1 | 4 | 0 |

## Q3. Shared weak dependencies (largest blast radius)

201 weak package versions in total.

| package version | score | OSV advisories | roots affected | ecosystems |
|---|---|---|---|---|
| npm:picocolors@1.1.1 | 3.2 | 0 | 5 | npm |
| npm:debug@4.4.3 | 2.8 | 0 | 4 | npm |
| npm:has-flag@4.0.0 | 3.5 | 0 | 3 | npm |
| npm:supports-color@8.1.1 | 3.7 | 0 | 3 | npm |
| npm:detect-libc@2.1.2 | 3.8 | 0 | 3 | npm |
| npm:caniuse-lite@1.0.30001832 | 4.5 | 0 | 3 | npm |
| npm:merge-stream@2.0.0 | 2.5 | 0 | 2 | npm |
| npm:@jridgewell/resolve-uri@3.1.3 | 2.8 | 0 | 2 | npm |
| npm:escalade@3.2.0 | 2.9 | 0 | 2 | npm |
| npm:generator-function@2.0.1 | 3.1 | 0 | 2 | npm |

By source repository:

| repository | score | package versions | roots affected | ecosystems |
|---|---|---|---|---|
| github.com/alexeyraspopov/picocolors | 3.2 | 1 | 5 | npm |
| github.com/debug-js/debug | 2.8 | 1 | 4 | npm |
| github.com/sindresorhus/has-flag | 3.5 | 1 | 3 | npm |
| github.com/chalk/supports-color | 3.7 | 2 | 3 | npm |
| github.com/lovell/detect-libc | 3.8 | 1 | 3 | npm |
| github.com/browserslist/caniuse-lite | 4.5 | 1 | 3 | npm |
| github.com/grncdr/merge-stream | 2.5 | 1 | 2 | npm |
| github.com/jridgewell/resolve-uri | 2.8 | 1 | 2 | npm |
| github.com/lukeed/escalade | 2.9 | 1 | 2 | npm |
| github.com/timothygu/generator-function | 3.1 | 1 | 2 | npm |

## Depth stratification (how truncation shifts risk)

| scope | cutoff | paths | unique deps | missing Scorecard | unique weak | weak w/o OSV | roots w/ weak | roots w/ OSV |
|---|---|---|---|---|---|---|---|---|
| all (14) | d<=1 | 117 | 115 | 17.4% | 27 | 27 | 9/14 | 1/14 |
| all (14) | d<=2 | 287 | 272 | 36.8% | 70 | 70 | 9/14 | 1/14 |
| all (14) | d<=3 | 403 | 376 | 36.4% | 116 | 116 | 10/14 | 2/14 |
| all (14) | d<=4 | 551 | 504 | 35.5% | 170 | 170 | 10/14 | 2/14 |
| all (14) | full | 642 | 556 | 33.5% | 201 | 201 | 10/14 | 2/14 |
| npm (7) | d<=1 | 90 | 89 | 18.0% | 24 | 24 | 7/7 | 1/7 |
| npm (7) | d<=2 | 253 | 242 | 39.7% | 65 | 65 | 7/7 | 1/7 |
| npm (7) | d<=3 | 367 | 345 | 38.6% | 111 | 111 | 7/7 | 2/7 |
| npm (7) | d<=4 | 515 | 473 | 37.0% | 165 | 165 | 7/7 | 2/7 |
| npm (7) | full | 606 | 525 | 34.7% | 196 | 196 | 7/7 | 2/7 |
| pypi (7) | d<=1 | 27 | 26 | 15.4% | 3 | 3 | 2/7 | 0/7 |
| pypi (7) | d<=2 | 34 | 30 | 13.3% | 5 | 5 | 2/7 | 0/7 |
| pypi (7) | d<=3 | 36 | 31 | 12.9% | 5 | 5 | 3/7 | 0/7 |
| pypi (7) | d<=4 | 36 | 31 | 12.9% | 5 | 5 | 3/7 | 0/7 |
| pypi (7) | full | 36 | 31 | 12.9% | 5 | 5 | 3/7 | 0/7 |

## Threshold sensitivity (weak_below = 4.0, 5.0, 6.0)

Ecosystems in snapshot: npm, pypi. crates.io is not included in this snapshot.

| weak_below | unique weak | all roots w/ weak | all median share | weak w/o OSV | strong roots w/ weak | strong median share |
|---|---|---|---|---|---|---|
| 4.0 | 159 | 9/14 | 20.8% | 197/197 (100.0%) | 5/8 | 20.8% |
| 5.0 | 201 | 10/14 | 37.1% | 251/251 (100.0%) | 5/8 | 25.0% |
| 6.0 | 247 | 11/14 | 55.7% | 305/308 (99.0%) | 6/8 | 46.5% |

Strong roots by ecosystem:

| ecosystem | weak_below | strong roots w/ weak | only via transitive | median weak share | weak w/o OSV |
|---|---|---|---|---|---|
| npm | 4.0 | 3/3 | 1 | 58.0% | 59/59 (100.0%) |
| npm | 5.0 | 3/3 | 0 | 74.0% | 69/69 (100.0%) |
| npm | 6.0 | 3/3 | 0 | 87.5% | 84/84 (100.0%) |
| pypi | 4.0 | 2/5 | 1 | 0.0% | 4/4 (100.0%) |
| pypi | 5.0 | 2/5 | 1 | 0.0% | 5/5 (100.0%) |
| pypi | 6.0 | 3/5 | 0 | 33.3% | 11/11 (100.0%) |
