# Production workload fixtures

The benchmark uses published, anonymized request traces. The workloads contain real prefix block identities. Token-count-only traces cannot reproduce the same block sharing. Download and verify the inputs from the Prefix Atlas tool directory with Python 3 and the zstd CLI.

```sh
python3 bench/fetch_traces.py mooncake /tmp/mooncake.jsonl
python3 bench/fetch_traces.py harvard /tmp/harvard.jsonl
```

| Fixture | Requests | Block references | Input bytes | SHA-256 of benchmark JSONL |
| --- | ---: | ---: | ---: | --- |
| Mooncake FAST’25 Tool and Agent | 23,608 | 409,616 | 4,415,857 | `48a2db1a13d3bc05e6330140c64f604ba366df20d3c9e128b5c35a01c1fa5f71` |
| FreeInference, May 17 root requests | 1,375 | 5,684,383 | 39,813,265 | `b55fe0c2c6b5e069bc1551159fdec4078e45842e5e3b7a5b0dd221c925260956` |

**Mooncake.** Qin et al., *Mooncake: Trading More Storage for Less Computation*, FAST ’25. This fixture is the complete released hour of Tool and Agent requests, unchanged at revision `3cca71daccf2a7afb8fe3f0295358f70e3a69fdb`. Each source hash describes a prefix through one 512-token page. The codec retains partial last pages. The pinned repository includes Apache and Mulan license files. The download script fetches the trace directly from its publisher. [Paper](https://www.usenix.org/conference/fast25/presentation/qin) · [Trace description](https://github.com/kvcache-ai/Mooncake/blob/main/FAST25-release/README.md)

**FreeInference.** Harvard MaDSys, *From Requests to Sessions: A Large-Scale Characterization of Human-Driven Agentic Workloads*. We selected the first released date, May 17, 2026, from dataset revision `bb26cf72c9c20f2b05f765d88548156a74d3c253`. The source is CC BY 4.0. The projection includes every top-level request in the day's 25 root sessions, stable-sorted by `start_ms`. It omits nested subagent requests and copies the ordered 16-token `block_ids` into `hash_ids`. The fixture sets `timestamp` to source start time in milliseconds, `output_length` to provider completion tokens, and `input_length` to 16 times the number of complete blocks under the trace's tokenizer. The projection deliberately retains four fields for comparable codec inputs. The provider's original prompt-token count can differ. [Dataset and attribution](https://huggingface.co/datasets/harvardMadsys/freeinference_agentic_trace) · [License](https://creativecommons.org/licenses/by/4.0/)

## Mooncake conversation

The FAST’25 Conversation workload contains 12,031 online requests sampled over one hour. The publisher released it separately from its Tool and Agent workload. The download helper verifies the original 3,029,533-byte JSONL against SHA-256 `b8cbb061a85206d729d91cdc2981f43c9e0d99209dce588d3af5f7934408b9df`. We used every request, stable-sorted by arrival, and excluded partial trailing 512-token pages. [Pinned trace and workload description](https://github.com/kvcache-ai/Mooncake/tree/3cca71daccf2a7afb8fe3f0295358f70e3a69fdb/FAST25-release)

| Capacity (pages) | Hit pages | Hit rate |
| ---: | ---: | ---: |
| 0 | 0 | 0.00% |
| 1,024 | 13,034 | 4.71% |
| 8,192 | 54,387 | 19.67% |
| 65,536 | 103,786 | 37.54% |
| 147,880 | 105,591 | 38.19% |
| 147,881 | 105,592 | 38.19% |

Of 276,491 complete page references, 170,899 distinct pages each require a first access. The remaining 105,592 references set the maximum possible hit count, first reached at 147,881 pages. We checked all six counts by replaying the source hash IDs through a page-by-page LRU cache, looking up the resident prefix at arrival and touching pages deepest first on completion.

```sh
python3 bench/fetch_traces.py conversation /tmp/conversation.jsonl
python3 mooncake.py --block-size 512 /tmp/conversation.jsonl > /tmp/conversation.tree
prefix-atlas /tmp/conversation.tree --capacities 0,1024,8192,65536,147880,147881
python3 bench/compare_curves.py --no-synthetic --prefix-capacities 0,1024,8192,65536,147880,147881 /tmp/conversation.tree
```

On the prepared tree the two native analyzers agreed at every tested budget. Median runtime over nine trials was 6.09 ms for Prefix Atlas and 5.50 ms for the expanded-page control. These measurements cover serial cache analysis and exclude JSONL import. [Trial times and machine details](bench/conversation_results.json)

## PrefixSim comparison

PrefixSim's LCP format serves offline simulation. Its encoder interns each block path to a dense ID and stores future accesses for each block, so oracle eviction policies can replay in one pass. Conversion adds fixed simulation fields and changes source IDs on every row of both fixtures. The format stores one sequential Zstandard stream with variable-size records and no row offsets. An application can keep the decoded trace in memory for repeated lookups. [LCP specification](https://github.com/cacheMon/PrefixSim/blob/160d5f81724dd9ec28b10d6abb64615e6adbb332/doc/lcp_format.md)

We built the unmodified upstream `traceConvLLM` converter at revision `160d5f81724dd9ec28b10d6abb64615e6adbb332` with libCacheSim submodule `3fa480b6894ed1b9f75b8a9c737a2e34c2ca6016`. Default LCP compression uses Zstandard level 8 with long-distance matching. These commands reproduce the comparison with that executable on the PATH.

```sh
traceConvLLM --input /tmp/mooncake.jsonl --output /tmp/mooncake.lcp.zst --block-size-tokens 512
traceConvLLM --input /tmp/harvard.jsonl --output /tmp/harvard.lcp.zst --block-size-tokens 16
wc -c /tmp/mooncake.lcp.zst /tmp/harvard.lcp.zst
```

| Fixture | LCP Zstandard bytes | Uncompressed LCP bytes consumed through middle row, starting at byte zero | Distinct positional IDs |
| --- | ---: | ---: | ---: |
| Mooncake | 785,875 | 4,210,772 | 183,300 |
| FreeInference | 886,332 | 45,453,504 | 655,155 |

The scan count includes the 8,192-byte header and each row through zero-based index `rows // 2`. Each row occupies 68 bytes plus 16 bytes per block in LCP v1. These counts describe logical decoder work. Physical I/O depends on compression and buffering. An independent comparison with indexed, key-preserving Zstandard frames is available in the benchmark harness. Dates and time units are carried as numeric values in this storage experiment. Running a time-aware LCP simulation requires normalization to seconds.

## Replay selected requests in GuideLLM

GuideLLM's Mooncake loader turns shared block IDs into shared synthetic prompt tokens. Export a chronological selection from an archive, then run the benchmark against an OpenAI-compatible endpoint with a tokenizer available to GuideLLM.

```sh
./prefixpack get toolagent.ppk 0 1 2 | python3 replay.py --block-size 512 --time-unit ms - replay.jsonl
guidellm run --backend kind=openai_http,target=http://localhost:8000 \
  --profile kind=replay \
  --data kind=mooncake,source.kind=json_file,source.path=replay.jsonl,hash_id_block_size=512
```

For a full archive, run `./prefixpack unpack toolagent.ppk raw.jsonl`, then `python3 replay.py raw.jsonl replay.jsonl`. Use `--block-size 16` and `hash_id_block_size=16` for the Harvard projection. A slice starts with an empty synthetic prompt cache. Include the preceding requests when the original warmup matters.

The adapter accepts ordered JSONL from a file or standard input, writes four GuideLLM fields, and rebases the first request to zero before converting timestamps to seconds. Choose `--time-unit s|ms|us|ns` to match the input. Named output files are replaced after successful validation. Piped output can contain earlier rows if a later row fails validation.

GuideLLM requires signed-32-bit nonnegative hash IDs. The adapter preserves available source IDs in that range, assigns spare IDs when a source label is wider or appears below another parent, and shares the assignment across all rows. Memory scales with distinct block paths. It checks token counts, number of blocks, ordering, and consistent partial-tail size for each reused prefix. Additional fields, including session graphs and request durations, are omitted. GuideLLM schedules these rows as separate requests.

Both production fixtures passed full export. The optional check below exercises the installed GuideLLM 0.8.1 JSON-file deserializer and prompt generator using a local byte tokenizer. It compares three generated prompt lengths, repeated/shared blocks and exact scheduled offsets through the archive → indexed lookup → export → deserializer path. It runs offline after installation. Server-side latency and cache-hit measurements require a serving endpoint.

```sh
make
python -m pip install 'guidellm==0.8.1'
python bench/check_guidellm.py
```

[GuideLLM trace-replay guide](https://vllm-project.github.io/guidellm/latest/guides/trace_replay/) · [Mooncake reader source](https://github.com/vllm-project/guidellm/blob/92799ecb9ff4c14d80efada9791d2aa6a5580ec0/src/guidellm/data/deserializers/trace_mooncake.py)

## llama.cpp prompt reuse

On 2026-11-25 we ran four serial, in-process completions with llama-cpp-python 0.3.16 and the stories260K GGUF on CPU. Each 33-token prompt contains two shared eight-token pages, two branch-specific pages and a different final token. Branch order is A, B, A, A. A fresh model instance starts each of the two runs. The active context holds 128 tokens. The second run also enables a 64 MiB LlamaRAMCache for saved inference states. [Fixture](https://huggingface.co/ggml-org/models/blob/499bc8821c6b12b4e53c5bffcb21ec206f212d81/tinyllamas/stories260K.gguf) · [Completion implementation](https://github.com/abetlen/llama-cpp-python/blob/v0.3.16/llama_cpp/llama.py)

| Request | Atlas hit pages at an eight-page budget | Active context, tokens reused | With snapshots, tokens reused |
| --- | ---: | ---: | ---: |
| A, first visit | 0 | 0 | 0 |
| B | 2 | 16 | 16 |
| A, return | 4 | 16 | 32 |
| A, consecutive | 4 | 32 | 32 |

The Atlas budget fits all six distinct complete pages. The engine check counts tokens passed to the real evaluation method during each one-token completion and subtracts that count from the prompt length. The unique tail always requires evaluation, so dividing reused tokens by eight gives complete hit pages. On the return to A, the active context retains the common prefix with B. Restoring a saved state also recovers A’s suffix. The capacities in pages and snapshot bytes describe different cache mechanisms. Agreement here applies to this controlled sequence; the check does not measure concurrent serving, latency or equal memory cost.

With the Prefix Atlas CLI on PATH and a Python environment with a C++ compiler, run:

```sh
python -m pip install llama-cpp-python==0.3.16
curl -fL https://huggingface.co/ggml-org/models/resolve/499bc8821c6b12b4e53c5bffcb21ec206f212d81/tinyllamas/stories260K.gguf -o /tmp/stories260K.gguf
python bench/check_llama_cpp.py /tmp/stories260K.gguf
```

The check verifies the model SHA-256, interns exact token prefixes for the CLI, and compares its cumulative counts with the engine’s per-request counts. It uses one CPU inference thread and requires no endpoint or GPU.

## Qwen Bailian API

On 2026-11-26 we tested the complete To-B trace from Alibaba’s Qwen serving cluster on Aliyun Bailian. The publisher describes this workload as API-driven task automation collected in December 2024. All 172,800 arrivals are included, from 0 to 7,199.97 seconds, with source order preserved at tied timestamps. Each request contributes its input hashes through the last complete 16-token block. Each prefix lookup starts at the root. Decode tokens are excluded. The original JSONL is 96,209,982 bytes. The download helper verifies its Git LFS SHA-256. [Pinned source and Apache 2.0 license](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912) · [Wang et al., USENIX ATC ’25](https://www.usenix.org/conference/atc25/presentation/wang-jiahao)

| Capacity in pages | Hit pages out of 9,794,201 references |
| ---: | ---: |
| 0 | 0 |
| 1,024 | 1,911,449 |
| 8,192 | 3,430,082 |
| 65,536 | 4,792,686 |
| 92,385 | 4,897,100 |
| 92,386 | 4,897,104 |
| 1,048,576 | 5,269,154 |
| 4,451,267 | 5,312,091 |

The half-hit threshold lies one page above 92,385, where the hit count falls one short of the 4,897,101 needed. Even an unlimited cache can serve only 54.24% of references under this serial model. We checked the ceiling directly from the JSONL by sorting the request paths lexicographically and counting new prefix pages after each path diverges from its predecessor. This gives 4,482,110 distinct prefix pages. Counting only the 3,768,974 distinct block IDs would imply 61.52% reuse and overcount potential hits by 713,136. The same block after two different prefixes needs distinct KV state.

The page-by-page native control matched the CLI’s hit counts at all eight budgets. Median times for the prepared tree over five runs were 210 ms for Prefix Atlas and 226 ms for the control. These timings exclude import, model execution and network I/O. [Raw timings, machine and output checksum](bench/qwen_api_results.json)

Run from the Prefix Atlas tool directory with the CLI installed:

```sh
python3 bench/fetch_traces.py qwen-api /tmp/qwen-api.jsonl
python3 mooncake.py --block-size 16 /tmp/qwen-api.jsonl > /tmp/qwen-api.tree
caps=0,1024,8192,65536,92385,92386,1048576,4451267
prefix-atlas /tmp/qwen-api.tree --capacities "$caps"
python3 bench/check_reuse_ceiling.py --block-size 16 /tmp/qwen-api.jsonl
python3 bench/compare_curves.py --no-synthetic --repeats 5 --prefix-capacities "$caps" /tmp/qwen-api.tree
```

## Weka Claude Code sessions

On 2026-11-28 we tested the first seven complete sessions in the first 32 MiB of SemiAnalysis’s May 12, 2026 Weka no-subagents JSONL release. These are top-level calls from production Claude Code traffic. The file uses session-local block IDs, a 64-token page and the proxy’s tokenizer. We excluded the incomplete eighth record. The seven sessions contain 761 requests across nine session/model pairs. This file-order sample does not estimate the distribution across all 949 sessions. [Pinned dataset, schema and Apache 2.0 license](https://huggingface.co/datasets/semianalysisai/cc-traces-weka-no-subagents-051226/tree/0ae681ae27a0e3e716b344cb21f1b01bb1313d52)

Each session/model pair starts with its own empty cache and receives the stated page budget. Requests are stable-sorted by recorded arrival within that pair. Counts below sum hits across pairs and use all 1,962,000 complete prompt-page references as the denominator. Partial tails and output tokens are excluded.

| Pages per cache | Serial LRU hit pages | Previous-request-only hit pages |
| ---: | ---: | ---: |
| 512 | 354,644 | 354,644 |
| 2,048 | 1,086,847 | 1,086,847 |
| 5,836 | 1,683,129 | 1,683,129 |
| 5,837 | 1,683,130 | 1,683,130 |
| 8,192 | 1,683,130 | 1,683,130 |
| 65,536 | 1,683,130 | 1,683,130 |

The comparison retains only the preceding request’s first *C* complete pages in each pair and counts its longest shared prefix with the new arrival. On these streams, looking farther back added zero hits at each tested capacity. There were 278,870 distinct full-prefix pages across the nine cold caches, so at most 1,683,130 references could hit. A budget of 5,837 pages per cache reached that ceiling; one fewer page lost one hit. This is a serial model result. It does not measure Claude’s deployed cache policy or a shared multi-session server.

The harness validates the byte-range SHA-256, converts each stream for the installed CLI, and independently replays full-prefix page identities through an ordered LRU cache. It also computes the adjacent-request control and the distinct-page ceiling. Run from the tool directory:

```sh
curl -fL --range 0-33554431 'https://huggingface.co/datasets/semianalysisai/cc-traces-weka-no-subagents-051226/resolve/0ae681ae27a0e3e716b344cb21f1b01bb1313d52/traces.jsonl' -o /tmp/weka-first-32m.jsonl.part
python3 bench/check_weka_sessions.py /tmp/weka-first-32m.jsonl.part
```

[Open the full Weka result and download its browser-ready capacity curve](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/weka/). Pass `--curve-out capacity.csv` to the checker to verify the previous-request comparison at every breakpoint for each stream.

## Qwen Bailian Thinking

On 2026-11-30 we tested Alibaba’s complete reasoning-intensive chat trace, a separate file from its API automation workload. It contains 10,812 arrivals spanning 7,191.734 seconds. The fetch helper verifies the Git LFS SHA-256 for the original 27,901,454-byte JSONL. We modeled one initially empty shared cache, stable-sorted requests by timestamp, and counted complete 16-token prompt pages. Output tokens are excluded. [Publisher’s workload descriptions, pinned trace and Apache 2.0 license](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912)

| Capacity in pages | Serial LRU hit pages | Preceding-request hit pages |
| ---: | ---: | ---: |
| 512 | 406,978 | 260,883 |
| 2,048 | 652,692 | 262,746 |
| 8,192 | 1,020,402 | 262,746 |
| 65,536 | 1,362,747 | 262,746 |

Both columns use the same 3,213,858 complete page references and arrival order. At capacity *C* the preceding-request control retains only the first *C* pages of the last arrival, then counts the new arrival’s contiguous matching prefix. At 8,192 pages, keeping older prefixes added 757,656 hits (23.57 percentage points). A separate lexicographic count on raw request paths found 1,726,171 distinct prefix pages, putting the maximum hit rate at 46.29%. The results cover serial prompt reuse with shared storage. Measuring Alibaba’s serving latency would also require its routing, concurrency and cache policy.

The native page-by-page control agreed at all four budgets. On the prepared tree, median times across five trials were 11.55 ms for Prefix Atlas and 48.28 ms for the control. These times exclude JSONL import. [Trial times, machine and checksums](bench/qwen_thinking_results.json)

Run from the tool directory with the CLI installed:

```sh
python3 bench/fetch_traces.py qwen-thinking /tmp/qwen-thinking.jsonl
python3 bench/compare_previous_request.py /tmp/qwen-thinking.jsonl --block-size 16
python3 bench/check_reuse_ceiling.py /tmp/qwen-thinking.jsonl --block-size 16
python3 mooncake.py --block-size 16 /tmp/qwen-thinking.jsonl > /tmp/qwen-thinking.tree
python3 bench/compare_curves.py --no-synthetic --repeats 5 --prefix-capacities 512,2048,8192,65536 /tmp/qwen-thinking.tree
```

## Qwen Bailian interactive chat

On 2026-12-01 we applied the 92,386-page budget previously measured for a 50% hit target on API automation to Alibaba’s separately released interactive-chat workload (To-C, trace A). We used all 43,058 arrivals in the chat file. Each replay starts with one empty shared cache, processes arrivals in stable timestamp order, and counts complete 16-token prompt pages. The budget was fixed before examining the chat curve. [Pinned publisher data, workload descriptions and license](https://github.com/alibaba-edu/qwen-bailian-usagetraces-anon/tree/5f7439c51ec248a0c585f7d90a41a6f57773b912)

| Full workload | Hits at 92,386 pages | Complete page references | Hit rate | Minimum pages for 50% |
| --- | ---: | ---: | ---: | ---: |
| API automation | 4,897,104 | 9,794,201 | 50.00% | 92,386 |
| Interactive chat | 2,246,056 | 6,253,601 | 35.92% | 251,302 |
| Thinking | 1,389,747 | 3,213,858 | 43.24% | Unreachable (46.29% ceiling) |

The chat budget needed to be 2.72 times the API budget to reach the same target. At 251,301 pages, chat had 3,126,800 hits, one short of the required 3,126,801. The next page brought the count to 3,126,802. Counting distinct full prefixes independently from the raw paths found 2,616,778 compulsory misses, giving a ceiling of 3,636,823 hits (58.16%). The page-by-page native control matched the weighted analyzer at all six tested chat budgets. The comparison measures serial prefix reuse. It excludes decode memory, routing, concurrency and latency. [Per-trial results and output checksum](bench/qwen_chat_results.json)

To reproduce from the tool directory with the CLI installed:

```sh
for workload in qwen-api qwen-chat qwen-thinking; do
  python3 bench/fetch_traces.py "$workload" "/tmp/$workload.jsonl"
  prefix-atlas "/tmp/$workload.jsonl" --block-size 16 --capacities 92386
done
caps=8192,65536,92386,251301,251302,2531228
python3 mooncake.py --block-size 16 /tmp/qwen-chat.jsonl > /tmp/qwen-chat.tree
prefix-atlas /tmp/qwen-chat.tree --capacities "$caps"
python3 bench/check_reuse_ceiling.py /tmp/qwen-chat.jsonl --block-size 16
python3 bench/compare_curves.py --no-synthetic --repeats 5 --prefix-capacities "$caps" /tmp/qwen-chat.tree
```
