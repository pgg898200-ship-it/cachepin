# Bulk search on llm-tokenizer's workload

The [upstream benchmark](https://github.com/smg-project/smg/blob/82c0f1fcd0ec44e29bb5dcb80ede1cd4c7a17eb3/crates/tokenizer/benches/stop_sequence_search.rs) from llm-tokenizer 2.0.0 searches one 50,000-byte ASCII buffer for 5, 20 or 50 literal markers sharing the same starting prefix. Its repeated sentence contains no marker. This replay extracts the two upstream search functions from the checksum-pinned crate. The Cargo lockfile selects the same aho-corasick and memchr versions as the upstream lockfile. Cutstream 0.2.0 searches the same buffer in one feed with a fresh cursor. Pattern compilation is outside all timings.

Two additional inputs probe the limits of the original fixture. The late-hit case appends the final marker to the text. The near-miss case replaces each occurrence of `Assistant:` with `<|stop_sequence_X|>`, creating 1,000 failed candidates in 59,000 bytes. Each positive control contains just one matching marker, so pattern priority cannot change the expected offsets. All three engines must return the expected match range or absence before timing begins.

## Results on 2026-12-01

Values are median wall microseconds per whole-buffer search, shown as first process / second process. Each process ran one warm-up round and nine measured rounds, rotating the three engines. Each timed batch searched the same buffer 256 times. The Rust driver black-boxes input and result. Cutstream includes one C ABI call per search. This measures hot-buffer host search without token decoding, output copying, multi-chunk release, or the rest of the SMG server.

| Input | Markers | Cutstream | Rust Aho–Corasick | Rust str::find loop |
| --- | ---: | ---: | ---: | ---: |
| Upstream no match | 5 | 0.587 / 0.432 | 0.459 / 0.458 | 19.07 / 19.69 |
| Upstream no match | 20 | 0.433 / 0.436 | 0.568 / 0.468 | 53.30 / 62.73 |
| Upstream no match | 50 | 0.435 / 0.435 | 0.466 / 0.468 | 96.79 / 108.48 |
| Late hit | 5 | 0.524 / 0.528 | 0.533 / 0.532 | 19.63 / 18.31 |
| Late hit | 20 | 0.555 / 0.527 | 0.552 / 0.535 | 54.96 / 51.54 |
| Late hit | 50 | 0.534 / 0.526 | 0.545 / 0.553 | 94.95 / 93.49 |
| Repeated near misses | 5 | 36.70 / 33.90 | 31.25 / 32.11 | 17.74 / 17.54 |
| Repeated near misses | 20 | 33.36 / 35.48 | 30.91 / 31.00 | 141.10 / 137.18 |
| Repeated near misses | 50 | 32.61 / 34.87 | 30.26 / 31.21 | 445.03 / 478.87 |

The five-marker upstream fixture changed winners between processes. Aho–Corasick beat Cutstream on every near-miss run. The simple find loop was fastest with five markers on that input. The timing differences on the late-hit fixture were small on this host. [All individual samples](../../evidence/llm-tokenizer-bulk.csv)

## Reproduction

On Linux with Python 3, Cargo, a C++17 compiler, GNU ar and libstdc++, run the following from the Cutstream directory. The driver retrieves the upstream crate and Cargo retrieves locked dependencies during setup. Each invocation builds in a temporary directory and starts a fresh benchmark process.

```sh
python3 compare/llm-tokenizer/run.py > process-1.csv
python3 compare/llm-tokenizer/run.py > process-2.csv
```

The recorded host reported AMD EPYC 9V74 on x86-64, GCC 14.2.0, Rust 1.85.1 and glibc 2.41. Upstream uses Criterion. This replay uses a common timer and a fixed batch size for all three engines. PGG ran both processes.
