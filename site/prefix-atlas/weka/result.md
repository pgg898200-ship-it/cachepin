# How much cache history did seven coding sessions need?

Prefix Atlas · 2026-11-30

Across 761 Claude Code requests, keeping the previous request’s prefix matched serial LRU at every whole-page budget.

At 2,048 pages per cache, each policy served 1,086,847 hits. Growing to 5,837 added 596,283 hits. One page below that budget lost exactly one hit. The 278,870 distinct prefix pages still required a first read.

The sample contains the first seven complete sessions in the first 32 MiB of the Weka no-subagents release. Nine session/model pairs each start with an empty cache. Within each pair, requests arrive in recorded order. Each page contains 64 tokens. The denominator is 1,962,000 complete input-page references.

The file contains 949 sessions. These seven appear first in file order. The result covers serial replay with a separate cache per session and model. Shared pools, concurrent requests and changes in serving latency need their own measurements.

For each stream we compared the full CLI curve with the number of pages shared by consecutive requests. Their changes in slope agree at every breakpoint. A separate page-by-page LRU replay checks the six budgets below.

| Pages per cache | Serial LRU hits | Previous-request hits |
| ---: | ---: | ---: |
| 512 | 354,644 | 354,644 |
| 2,048 | 1,086,847 | 1,086,847 |
| 5,836 | 1,683,129 | 1,683,129 |
| 5,837 | 1,683,130 | 1,683,130 |
| 8,192 | 1,683,130 | 1,683,130 |
| 65,536 | 1,683,130 | 1,683,130 |

[Download the exact curve](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/weka/capacity.csv), open the [capacity calculator](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/weka/../), and choose **Open curve…**.

On Linux x86-64 (glibc 2.17+) or ARM64 with Python 3.9+:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --no-index --only-binary=:all: \
  --find-links https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/dist/ \
  prefix-atlas==0.1.0
curl -fL --range 0-33554431 \
  'https://huggingface.co/datasets/semianalysisai/cc-traces-weka-no-subagents-051226/resolve/0ae681ae27a0e3e716b344cb21f1b01bb1313d52/traces.jsonl' -o weka.part
curl -fL 'https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/main/tools/prefix-atlas/bench/check_weka_sessions.py' -o check_weka_sessions.py
python check_weka_sessions.py weka.part --curve-out capacity.csv
```

[SemiAnalysis dataset](https://huggingface.co/datasets/semianalysisai/cc-traces-weka-no-subagents-051226/tree/0ae681ae27a0e3e716b344cb21f1b01bb1313d52) · [Replay method](https://github.com/pgg898200-ship-it/cachepin/blob/59698e27f89f9f8660c6498bb19b3a015aa9e28b/tools/prefix-atlas/trace_sources.md#weka-claude-code-sessions)
