# Reproduce the native benchmark

Run from the repository root with GCC or clang and a C++17 standard library.

```sh
make tests/benchmark
./tests/benchmark 200000 5
```

[native.csv](native.csv) records medians in milliseconds from a Linux x86-64 container, AMD EPYC 9V74, g++ 14.2.0, flags `-O3 -std=c++17 -Wall -Wextra -Wpedantic`. One thread processed 200,000 paired integer service durations from the deterministic generator in [tests/reference.hpp](../tests/reference.hpp). Groups contain eight leaves. A correlated base delay, replica-local jitter and occasional long service times produce heterogeneous races. Test SLO is 7,500 μs, and grid spacing is 32 μs. Each method warms up once, then rotates its order over five repetitions. Times exclude trace generation, CSV parsing and output serialization. Every output field is compared for exact equality outside the timed interval.

| Method | Measured operation | Storage beyond input and output |
|---|---|---|
| Compiled | Build fixed-grid accumulator from input pairs and finalize all results | O(K) |
| Direct | Evaluate every leaf at every delay, aggregate leaves and fanout misses | O(1) |
| Sorted build + scan | Construct sorted raw breakpoint arrays and sweep once | O(N) |
| Sorted warm scan | Reuse those arrays with the same SLO and a new grid | O(N) retained index |

Here N counts leaves and K counts grid points. Direct wins for a single delay on this host. A sorted index can serve fresh grids quickly after the raw events have been sorted. The fixed-grid kernel is designed for streaming ingestion when the grid is known up front. A saved CSV also supports instant lookup for a previously evaluated delay. Benchmarks are synthetic, machine-specific, and establish no production latency improvement.

## Ten-million-leaf streaming stress test

```sh
make benchmarks/stream
./benchmarks/stream 10000000 1 5
./benchmarks/stream 10000000 4 5
```

This Linux stress harness generates each pair inside the timed ingest loop, discards it after accumulation, closes each group of eight, and evaluates 16,384 integer delays at a 7,500 μs deadline. Each worker owns a contiguous partition of complete groups. Ingestion includes grid initialization and thread startup/join. Merge and finalization are independently timed. A direct replay oracle regenerates all ten million rows outside the timed region and verifies all outcome fields at seven delays. The full-output hash also matches across worker counts and all trials. No CSV parsing, network traffic, or external service is involved.

| Workers | Median ingest | Leaves/s | Median merge | Median snapshot | Peak RSS |
|---:|---:|---:|---:|---:|---:|
| 1 | 117.338 ms | 85.2 million | — | 0.147 ms | 3,152 KiB |
| 4 | 85.995 ms | 116.3 million | 0.270 ms | 0.275 ms | 5,468 KiB |

Same host and compiler as above. Peak RSS is the Linux process high-water mark from getrusage over five trials. Timing and memory accounting under virtualization can vary. Raw results are in [stream-1.csv](stream-1.csv) and [stream-4.csv](stream-4.csv).

## Bounded-time histogram

```sh
make benchmarks/dense
./benchmarks/dense
```

[dense.csv](dense.csv) measures a second exact competitor on the same deterministic trace. It builds four 32-bit frequency counters at each integer microsecond through a known trace bound of 103,000 μs. Prefix counters and first moments recover outcomes when scanning new grids through this range at the same SLO. Each method warms up, then rotates timing order across nine trials, checking every field against the sorted event-sweep reference.

For 1,024 delays the full-domain histogram took 0.8944 ms to build and scan, compared with 1.0727 ms for Racecurve in this run. Its warm scan took 0.0547 ms. The histogram used 1,648,032 bytes of counter storage versus 49,152 for Racecurve's grid bins, excluding output buffers and common scalar fields. This benchmark favors the histogram by providing the bound in advance, and the histogram delivers flexibility by answering additional grids within that bound. An implementation tailored to a single query horizon could also truncate out-of-range events with overflow aggregates. Raw process RSS is reported only for the separate streaming test above.

## Censored winner logs: single queries versus batch sweeps

Use this benchmark to decide whether the Python bounds index pays for itself on a recorded trace. It covers the GPUHedge MOSS-TTS holdout (36 RunPod/Modal pairs) and Racecurve's measured loopback sample (1,000 pairs). Each recorded pair appears once. The driver simulates a winner log at 10 seconds and 1,177 µs respectively, retaining only the winner and elapsed time. The original data are complete pairs. See the [pinned upstream checksum, split and Apache-2.0 provenance](../external/README.md).

From the source root, with Python 3.10+ and NumPy installed:

```sh
python3 -m pip install numpy==2.3.5
python3 benchmarks/censored.py > my-timings.json
```

Use `--moss /path/to/moss_rounds.jsonl` for an offline run. One timer uses the logging delay. Grids of 16, 256 and 1,024 timers span zero through the deadline (60 s or 6 ms), inclusive. Each method returns the lower and upper bounds on launches, misses and total response time. Every timed result is checked against a direct broadcast replay outside the timed region.

* **Racecurve** constructs the Python bounds index, then calls its ordinary single-delay query method for each timer.
* **NumPy scan** broadcasts each batch of up to 128 timers over every observation and reduces the resulting arrays.
* **NumPy sorted** sorts primary durations, late-primary backup durations and positive primary-minus-backup savings. Prefix sums and vectorized binary searches answer a batch without constructing a request-by-delay matrix.

Build-and-query timings begin with the same decoded interval objects and include conversion to arrays where needed. Reuse timings begin with the corresponding index or arrays resident in memory. All timings include materializing the method's native result, exclude input parsing, serialization and oracle checks, and use one warmup plus 18 order-rotated trials. NumPy uses floating-point infinity for unknown endpoints. The finite integer sums in these two fixtures are exactly representable. This baseline targets winner logs with one observed completion per request.

**Median elapsed time, microseconds.** Within each cell, the first number is the AMD EPYC 9V74 run and the second is the Intel Xeon Platinum 8375C run. PGG ran both. The JSON reports contain all trials, software versions and input checksums.

| Trace and operation | Racecurve | NumPy scan | NumPy sorted |
| --- | ---: | ---: | ---: |
| GPUHedge, 1 timer, build and query | 22.9 / 40.9 | 33.8 / 49.0 | 81.2 / 123.0 |
| GPUHedge, 1 timer, reuse | 2.2 / 4.7 | 21.3 / 29.7 | 23.2 / 37.3 |
| GPUHedge, 1,024 timers, build and query | 1,118 / 1,701 | 611 / 704 | 151 / 232 |
| Loopback, 1 timer, build and query | 651 / 1,018 | 391 / 478 | 519 / 607 |
| Loopback, 1,024 timers, build and query | 1,984 / 3,008 | 6,836 / 10,941 | 663 / 877 |

For repeated individual queries on the GPUHedge holdout, Racecurve answered 6.4–9.8× as fast as the faster NumPy comparator, using unrounded medians. For a fresh 1,024-timer batch on the same holdout, NumPy sorted was about 7.4× faster than Racecurve. On the larger loopback sample Racecurve beat a broadcast scan for the full grid, while the sorted competitor still won. These measurements concern local analysis time. They do not measure RPC latency or cloud inference cost. [AMD raw timings](censored.json) · [Intel raw timings](censored-hub.json) · [Driver and exact comparators](censored.py)
