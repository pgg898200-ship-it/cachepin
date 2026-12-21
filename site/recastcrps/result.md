# When does a forecast need a new score?

A live verifier may need an updated continuous ranked probability score (CRPS) after one ensemble member changes. An archive job can wait until a forecast cycle is complete. This replay compares both decisions on 31-member NOAA GEFS forecasts for Hurricanes Lee, Milton and Beryl. [Replay all 353 cycles offline](#replay-all-353-cycles-offline), [time both scoring schedules](#run-the-comparison), [test unequal member weights](#what-changes-when-one-member-has-twice-the-weight), or [generate the Otis forecasts from NOAA](#score-hurricane-otis-from-noaa-forecast-files).

![On the Xeon, with setup included, RecastCRPS took 0.678 microseconds per member submission and scoringrules Numba batch took 0.697. Per completed forecast cycle the same methods took 17.517 and 5.380 microseconds.](scoring-frequency.svg)

The first figure shows the December 10 Xeon 8370C run.

## Score each member submission

For each of 32 storm and verifying-time pairs, the first complete forecast initialized the ensemble. The next 297 complete forecasts supplied **9,207 member submissions**, including 471 unchanged winds. RecastCRPS replaced one named member and returned its score immediately. A batch calculation constructed the intermediate forecasts and scored each group together after its submissions were available.

On the December 10 Xeon run, including setup, RecastCRPS took 0.678 µs per submission and Numba batch took 0.697 µs. Their seven run averages overlapped (0.603–0.746 and 0.687–0.813 µs respectively). With setup excluded, the score loops took 0.279 and 0.273 µs per submission. Calling the public scoringrules Numba API separately for each submission took 25.667 µs per score with setup excluded.

## Score only completed cycles

For one score per completed forecast, the methods started from the same lists of wind estimates. The Numba batch took 5.380 µs per cycle across **297 scored cycles**, including conversion and scoring. RecastCRPS updated every slot and scored once at the end of the cycle, taking 17.517 µs. A verifier that can wait for complete forecasts can use this batch path directly.

| Method | Every submission (µs/update) | Completed only (µs/cycle) |
| --- | ---: | ---: |
| RecastCRPS | 0.678 | 17.517 |
| scoringrules NumPy, one call per score | 45.506 | 48.399 |
| scoringrules Numba, one call per score | 25.680 | 30.070 |
| scoringrules NumPy, batch | 1.176 | 8.367 |
| scoringrules Numba, batch | 0.697 | 5.380 |

Both columns include setup. Each value is the median of seven whole-replay averages after a warm-up on one pinned Intel Xeon Platinum 8370C core. Setup includes the 4,097-value support and initial members for RecastCRPS, or construction of the intermediate matrices for the per-submission batch. Disk I/O and compilation are excluded. Individual request latencies were not measured.

The archives contain complete forecast snapshots in integer knots. The replay simulates within-cycle arrival in CSV column order. All five methods agreed within 10⁻¹⁰ knots for the scored cases. For cycles with missing members, use the [separate xskillscore replay](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/examples/README.md#score-forecasts-with-missing-members-in-xskillscore).

## The same forecasts on ARM64

On December 11, PGG ran the same scoring script, fixtures and dependency versions on one pinned Arm Neoverse-N2 core. RecastCRPS installed from the hash-checked CPython 3.12 ARM64 wheel. One snapshot initialized each of the 32 ensembles. As on the Xeon, all 9,207 intermediate RecastCRPS scores matched the NumPy batch reference exactly.


| Neoverse-N2 method | Each submission (µs/update) | Completed only (µs/cycle) |
| --- | ---: | ---: |
| RecastCRPS | 0.662 | 15.406 |
| scoringrules Numba, one API call per score | 17.063 | 19.704 |
| scoringrules Numba, batch | 0.843 | 4.052 |

The columns include setup and report medians of seven whole-replay averages after warm-up. When each submission needed an immediate answer, RecastCRPS took 0.662 µs and a separate scoringrules Numba API call took 17.063 µs per submission. For a verifier with all 31 winds available, the Numba batch took 4.052 µs per completed cycle against RecastCRPS’s 15.406. These are results on two specific hosts. [ARM64 timing trials](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/verification/2026-12-11/arm64/storm_revisions.json) · [CPU details](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/verification/2026-12-11/arm64/lscpu.txt) · [Public verification job](https://github.com/pgg898200-ship-it/streamsieve/actions/runs/48809628508/job/150069221548)

## Install the corrected source on CPython 3.9

RecastCRPS expects forecast values in integer ticks. On CPython 3.9 the original 0.1.0 source archive accepted 1.9 as 1. In the example below, that changed the score against an observation of 3 from 1.0 to 2.0. The corrected source raises TypeError and keeps the previous forecast of 2, so the score stays 1.0.

Start with CPython 3.9, its development headers and a C++17 compiler. Both distributions report version 0.1.0. To upgrade an existing 3.9 environment, activate it and run the same pip command with --force-reinstall.

```sh
python3.9 -m venv recast39
. recast39/bin/activate
python -m pip install --force-reinstall 'https://codeload.github.com/pgg898200-ship-it/streamsieve/tar.gz/5ab85f76e625e2042414bfe52f8f16ca1fd11f9c#subdirectory=integrations/recastcrps'
python - <<'PYTHON'
from recastcrps import Ensemble
panel = Ensemble(range(5), slots=1)
panel.set(0, 2)
try:
    panel.set(0, 1.9)
except TypeError as exc:
    print(type(exc).__name__, exc, sep=": ")
print(panel.score(3))
PYTHON
```

Expected output on CPython 3.9:

```text
TypeError: 'float' object cannot be interpreted as an integer
1.0
```

[Installation guide and supported builds](https://github.com/pgg898200-ship-it/streamsieve/blob/e3005e6437bf28d2a8ca3a8e7f7bc7c01f480f1e/integrations/recastcrps/README.md#try-it)

## Replay all 353 cycles offline

[Download the GEFS replay ZIP](https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/offline/recastcrps-0.1.0-gefs.zip) on a connected machine, then copy the 62,892-byte archive to the Linux worker. It includes six NOAA-derived forecast tables, the scoring script, and hash-pinned RecastCRPS 0.1.0 wheels for x86-64 and ARM64. Use CPython 3.12 with venv and pip, and glibc 2.24 or newer.

From the directory containing the ZIP, verify the release digest and run the bundled replay:

```sh
echo '9c72b29060499e127380f0d652abc1abd3b24d69dcbd4e6270095b70f2804971  recastcrps-0.1.0-gefs.zip' | sha256sum -c -
python3.12 -m zipfile -e recastcrps-0.1.0-gefs.zip .
cd recastcrps-gefs
python3.12 -m venv env
env/bin/python -m pip --isolated install --no-cache-dir --disable-pip-version-check --no-index --only-binary=:all: --find-links=wheels --require-hashes -r requirements.txt
env/bin/python replay/partial_cycles.py
```

Expect 132 Lee cycles, 63 Milton cycles and 158 Beryl cycles. The 24 incomplete cycles account for 672 active-member withdrawal checks and 72 absent slots. The script compares scores against a direct pairwise calculation using Python’s standard library. [Archive contents and data provenance](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/offline/README.md)

## Withdraw a weighted member from an incomplete forecast

Give the control member (AC00) twice the mass of each perturbed member. AC00 was absent from two partial Lee forecasts, so each reported member had mass one in those cycles. Withdrawing a reported member redistributes its probability among those remaining. Withdrawing an absent member returns no score (Python `None`).

Across 353 Lee, Milton and Beryl forecast cycles, RecastCRPS 0.1.0 agreed with a weighted empirical CDF calculation on 11,224 scores within 10⁻¹⁰ knots. The 329 complete cycles accounted for 10,528 scores. The 24 incomplete cycles contributed 696 scores (24 full forecasts and 672 active-member withdrawals), plus 72 absent-member withdrawals that returned `None`. These counts check the scoring calculation with illustrative weights.

On a connected machine, download the companion script alongside the [replay ZIP](#replay-all-353-cycles-offline) and verify the script digest. Copy both files to the worker.

```sh
curl -fsSL https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/a274b02afcbbdbf5c7cac3277c812952893f65da/integrations/recastcrps/replay/weighted_withdrawals.py -o weighted_withdrawals.py
echo 'c4c16704c3421f5a676c37a0f95f45b1faa1800e8b7e937ea004b24fae4ebbe2  weighted_withdrawals.py' | sha256sum -c -
```

Follow the ZIP setup above. From inside the extracted `recastcrps-gefs` directory, use its existing environment and fixtures. This step runs offline.

```sh
cp ../weighted_withdrawals.py replay/
env/bin/python replay/weighted_withdrawals.py --control-weight 2
```

For Lee, Milton and Beryl respectively, the script reports 212, 60 and 424 partial-panel scores, and 44, 4 and 24 absent slots. [Replay source and per-storm counts](https://github.com/pgg898200-ship-it/streamsieve/blob/1a51865810ddc0aabdb06090d6034f86f6b07361/integrations/recastcrps/replay/README.md#check-weighted-withdrawals-on-complete-and-partial-forecasts)

## Score Hurricane Otis from NOAA forecast files

For five daily 12 UTC verification times from October 21–25, 2023, NOAA’s eastern Pacific GEFS files contain 45 complete forecasts and 14 partial forecasts. One of the 60 candidate cycles had no usable panel. Among the 59 scored cycles, retaining missing members’ previous winds changed the equal-weight score in 10.

The largest change came from the October 24 18 UTC forecast verifying October 25 at 12 UTC, when the observed wind was 85 knots. Its 30 reported members scored 53.840000 knots. Adding AP26’s previous wind of 16 knots from six hours earlier raised the score to 54.202914 knots, a difference of +0.362914 knots.

![30 reported winds scored 53.840000 knots. Including the stale AP26 wind gave 31 members and 54.202914 knots.](otis-ap26.svg)

A separate weighted replay gives the control member mass two and each perturbed member mass one. All 1,869 full-forecast and single-member withdrawal scores (1,440 on complete forecasts and 429 on partial forecasts) agreed with the empirical CDF calculation. Withdrawing an absent member returned no score in 19 cases.

From an empty directory with Git and CPython 3.12 on x86-64 or ARM64 Linux (glibc 2.24 or newer), install the hash-checked wheel and generate the two Otis CSVs from NOAA. The last two commands can run offline with the generated CSVs.

```sh
git init -q otis-replay
cd otis-replay
git fetch -q --depth=1 https://github.com/pgg898200-ship-it/streamsieve.git 8294abe7348dd0be0da0514a52b9a1b6bae0a26b
git checkout -q --detach FETCH_HEAD
cd integrations/recastcrps
python3.12 -m venv .venv
. .venv/bin/activate
python -m zipfile -e offline/recastcrps-0.1.0-gefs.zip .
python -m pip install --no-index --only-binary=:all: --find-links=recastcrps-gefs/wheels --require-hashes -r recastcrps-gefs/requirements.txt
python replay/extract_lee.py --storm otis --output-dir otis-data
python replay/extract_lee.py --storm otis --partial-only --output-dir otis-data
python replay/weighted_withdrawals.py --replay-dir otis-data --control-weight 2 otis
python replay/partial_cycles.py --replay-dir otis-data otis
```

[NOAA source decks, CSV digests and per-cycle checks](https://github.com/pgg898200-ship-it/streamsieve/blob/8294abe7348dd0be0da0514a52b9a1b6bae0a26b/integrations/recastcrps/replay/README.md#replay-hurricane-otis-from-noaa-forecast-files)

## Run the comparison

To measure the five scoring methods, start in an empty directory on x86-64 or ARM64 Linux with glibc 2.24 or newer, CPython 3.12, Git and taskset. The command installs the hash-checked RecastCRPS 0.1.0 wheel and scoringrules 0.12.0, then writes the individual timing trials to `replay.json`. The final line prints `32 9207 297` for initialized ensembles, member submissions and completed cycles.

```sh
git init -q storm-replay
cd storm-replay
git fetch -q --depth=1 https://github.com/pgg898200-ship-it/streamsieve.git 72953f60ead5431551d407effa154ec360cdadc7
git checkout -q --detach FETCH_HEAD
cd integrations/recastcrps
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r https://raw.githubusercontent.com/pgg898200-ship-it/streamsieve/a7d9cd5a77f8cb995b8106eb0c671f949d7c108f/integrations/recastcrps/wheels/requirements-linux-cp312.txt
python -m pip install 'scoringrules[numba]==0.12.0' 'numpy==2.3.5' 'scipy==1.17.0' 'numba==0.68.1' 'llvmlite==0.50.0' 'array-api-compat==1.16.0'
cpu=$(python -c 'import os; print(min(os.sched_getaffinity(0)))')
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 taskset -c "$cpu" python comparison/storm_revisions.py > replay.json
python -c 'import json; d=json.load(open("replay.json")); print(d["panels"], d["revisions"], d["completed_cycle_comparison"]["cycles"])'
```

The pinned default-branch revision includes all three storm fixtures, the offline kit, and both machines’ timing records. [Benchmark source](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/comparison/storm_revisions.py) · [Seven Xeon timing trials and versions](https://github.com/pgg898200-ship-it/streamsieve/blob/72953f60ead5431551d407effa154ec360cdadc7/integrations/recastcrps/comparison/storm_revisions.json) · [Forecast data and attribution](https://github.com/pgg898200-ship-it/streamsieve/blob/58c960c3b1926e2dd0b65fa2c8bbd601c580756d/integrations/recastcrps/replay/README.md#score-cycles-with-missing-members)

## What changes when one member has twice the weight?

Across 329 complete Lee, Milton and Beryl forecast cycles, giving the GEFS control member (AC00) mass two and each of the 30 other members mass one lowered empirical CRPS in 135 cycles and raised it in 194. No cycle tied within 10⁻¹⁰ knots. These are retrospective scores against observed wind, in knots. The weights are illustrative.

The biggest change was −0.796092 knots for Beryl’s June 29, 2024, 12 UTC forecast verifying July 1 at 12 UTC. Doubling AC00’s weight moved the score from 45.939646 to 45.143555 knots.

From an empty directory on CPython 3.12 Linux (x86-64 or ARM64, glibc 2.24 or newer), install the matching wheel from the checkout’s offline kit. The example checks the full ensemble and each single-member withdrawal against xskillscore. Withdrawing a member removes its probability mass and renormalizes the remaining members.

```sh
git init -q weighted-gefs
cd weighted-gefs
git fetch -q --depth=1 https://github.com/pgg898200-ship-it/streamsieve.git 0c10f92a4d76594443fc7b7d86938f4432a58cf7
git checkout -q --detach FETCH_HEAD
cd integrations/recastcrps
python3.12 -m venv .venv
. .venv/bin/activate
python -m zipfile -e offline/recastcrps-0.1.0-gefs.zip .
python -m pip install --no-index --only-binary=:all: --find-links=recastcrps-gefs/wheels --require-hashes -r recastcrps-gefs/requirements.txt
python -m pip install 'xskillscore==0.0.29'
python examples/xskillscore_withdrawals.py --control-weight 2
```

The script checks 10,528 scores. [Weighted example and storm results](https://github.com/pgg898200-ship-it/streamsieve/blob/0c10f92a4d76594443fc7b7d86938f4432a58cf7/integrations/recastcrps/examples/README.md#give-the-control-member-double-weight) · [xskillscore member weights](https://xskillscore.readthedocs.io/en/stable/api/xskillscore.crps_ensemble.html)
