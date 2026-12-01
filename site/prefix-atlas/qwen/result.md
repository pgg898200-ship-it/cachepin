# Does the API cache budget carry over to chat?

Prefix Atlas · December 1, 2026

One cache budget reached three different hit rates across Alibaba’s complete Qwen Bailian workloads. Each replay starts with one empty cache and counts hits on complete 16-token input pages in stable arrival order.

| Workload | Requests | Hits at 92,386 pages | Page references | Minimum pages for 50% |
| --- | ---: | ---: | ---: | ---: |
| [API automation](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/?trace=qwen-api#trace) | 172,800 | 4,897,104 | 9,794,201 | 92,386 |
| [Interactive chat](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/?trace=qwen-chat#trace) | 43,058 | 2,246,056 | 6,253,601 | 251,302 |
| [Thinking](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/?trace=qwen-thinking#trace) | 10,812 | 1,389,747 | 3,213,858 | Unreachable |

Chat’s 251,301-page cache served 3,126,800 hits, one short of the required 3,126,801. The next page delivered two additional hits. Thinking’s ceiling is 46.29%. These results measure serial prompt reuse. GPU latency, routing, decode and concurrency require additional measurements.

## Reproduce

On Linux x86-64 (glibc 2.17+) or ARM64 with Python 3.9+, install the released wheel. The helper downloads all three pinned upstream JSONL files and checks each SHA-256. Each CSV can be opened in the [capacity calculator](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/).

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --only-binary=:all: --find-links https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/dist/ prefix-atlas==0.1.0
curl -fsSL https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/c3d3f0fde369ad05b4150d29db505c52375f3d5e/tools/prefix-atlas/bench/fetch_traces.py -o fetch_traces.py
for trace in api chat thinking; do
  python fetch_traces.py "qwen-$trace" "$trace.jsonl"
  prefix-atlas "$trace.jsonl" --block-size 16 --curve > "$trace.csv"
done
```

## Use the AIPerf quickstart input

The [NVIDIA AIPerf Bailian quickstart](https://docs.nvidia.com/aiperf/dev/tutorials/datasets-inputs/profile-with-bailian-traces) creates `bailian_short.jsonl` from the first 50 records of the interactive-chat file. After the reproduction steps above, create the same subset and run:

```sh
head -n 50 chat.jsonl > bailian_short.jsonl
prefix-atlas bailian_short.jsonl --block-size 16 --capacities 512,2048,8192
```

The three rows report 866, 1,028 and 1,030 hits out of 7,198 input-page references. The full workload contains 43,058 requests. This preflight reads the same input independently of the inference server.

Every displayed count uses the original full-precision curve. [Source and Apache 2.0 license](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912) · [Protocol and controls](https://github.com/pgg898200-ship-it/cachepin/blob/c3d3f0fde369ad05b4150d29db505c52375f3d5e/tools/prefix-atlas/trace_sources.md#qwen-bailian-interactive-chat).
