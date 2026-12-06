# Cutstream

**Send the safe bytes of a model response as soon as they arrive.** Compile your gateway's literal stop strings once. Each C++ stream needs one four-byte cursor, regardless of marker length. A feed returns up to two borrowed spans in emission order. It allocates no memory.

[Try the interactive replay](https://pgg-cutstream.tancurl3.chatgpt.site) · [Native implementation](include/cutstream.hpp) · [Python adapter for streamed chat content](examples/gateway.py) · [Reproduce the SDK replay](examples/replay_sdk.py)

With the stop string `</tool>`, the chunk `hello </to` releases `hello ` immediately. The cursor identifies the withheld `</to` in the shared dictionary. If the next chunk is `ol>tail`, the stream stops after its third byte. If the next chunk is `ast`, the stream releases `</toast`. No caller-owned copy of the preceding chunk needs to survive.

Replay a captured chat stream with a coding agent. Install the [audit-stop-stream skill](https://github.com/pgg898200-ship-it/cachepin/tree/main/skills/audit-stop-stream) in your project:

```sh
npx skills add pgg898200-ship-it/cachepin --skill audit-stop-stream
```

## Measured performance

A public GitHub Actions run compiled Cutstream and TurboSpark v0.7.1's original Rust matcher on an Intel Xeon 6975P-C. Both consumed the same chunks, materialized owned output strings and checked the bytes, frame boundaries and terminal flags against an independent oracle.

| Stops | Chunk size | Cutstream | TurboSpark | Throughput ratio |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 4 bytes | 253.2 MiB/s | 17.6 MiB/s | 14.4× |
| 1 | 32 bytes | 688.7 MiB/s | 45.2 MiB/s | 15.2× |
| 4 | 4 bytes | 248.4 MiB/s | 4.9 MiB/s | 51.1× |
| 4 | 32 bytes | 542.1 MiB/s | 9.2 MiB/s | 58.6× |

These are medians of five alternating samples on 32 interleaved synthetic ASCII streams. Dictionary construction was excluded from both timings. TurboSpark also handles Unicode text, and competing matches can follow different policies. The workloads ensure the two policies agree. [Public run](https://github.com/pgg898200-ship-it/cachepin/actions/runs/45065919328) · [Raw samples](evidence/turbospark-ci.json) · [Reproduction](compare/turbospark/README.md)

A second CI run repeated the same four fixtures on an AMD EPYC 7763 and an ARM64 hosted runner. Cutstream's throughput ratio ranged from **13.0× to 52.9× on AMD** and **14.8× to 64.0× on ARM64**. Both architectures also ran the native differential suite and the CPython tests. [Two-architecture CI run](https://github.com/pgg898200-ship-it/cachepin/actions/runs/45066460621) · [AMD samples](evidence/turbospark-x86_64.json) · [ARM64 samples](evidence/turbospark-arm64.json)

**Where it pays off.** On a separate AMD EPYC 9V74, an owned-output replay of 300 recorded SDK deltas across 512 streams took 20.41 CPU ns/feed against 48.39 for llama.cpp's pinned stop-search functions in a bounded-buffer adapter. A native 32-marker near-miss workload with 4,096 interleaved streams took 8.85 CPU ns/feed against 132.43 for a grouped prefix rescanner with equivalent release timing. The results cover host-side matching and emission. [llama.cpp replay](compare/llamacpp.py) · [Raw samples](evidence/llamacpp.csv) · [Native benchmark](bench/README.md)

**Where it loses.** In the published 0.1.0 benchmark with four stops and 256-byte chunks, fixed-window search took 39.06 CPU ns/feed against Cutstream's 92.77, at the cost of later release. Compiling a fresh one-stop plan for a 64-byte response delivered in one chunk took 1.36 µs in Cutstream against 1.05 µs in vLLM's Python routines. For four-byte chunks with four reusable markers, the same vLLM comparison took 880 ns/feed against Cutstream's 110. [Native samples](bench/results.csv) · [Pinned vLLM routines, cold and warm results](compare/README.md)

The [0.2.0 bulk comparison](bench/README.md#bulk-chunks-with-four-marker-starts) repeats that workload and adds an early-stop loss case. The 0.2.0 header took 31.01 CPU ns/feed on the ordinary bulk fixture and 30.52–30.76 on the early stop, where fixed-window search took 25.15–26.61.

On [llm-tokenizer’s whole-buffer search workload](compare/llm-tokenizer/README.md), the five-marker no-match case changed winners between processes. With 1,000 marker-like near misses, Rust Aho–Corasick beat Cutstream at all three marker counts, and a loop over `str::find` was fastest with five markers.

## Install

For C++17, copy [cutstream.hpp](include/cutstream.hpp) into your include path. For Python 3.10+ with a C++17 compiler, install the [verified source package](https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz) or install from the public source branch. Verify the archive against the [0.2.0 SHA-256 checksum](https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/cutstream-v0.2/cutstream/release/0.2.0.sha256).

```sh
python -m pip install 'pgg-cutstream @ git+https://github.com/pgg898200-ship-it/cachepin.git@cutstream-v0.2#subdirectory=cutstream'
printf 'hello </tool>trailing' | cutstream --stop '</tool>'
```

```python
from cutstream import Plan

stops = Plan([b"</tool>", b"<|im_end|>"])  # one immutable plan for all requests
s = stops.stream()
assert s.feed(b"hello </to") == b"hello "
assert s.feed(b"ol>trailing") == b""
assert (s.match, s.consumed, s.done) == (0, 3, True)
```

`plan.filter(byte_chunks)` and `plan.afilter(async_byte_chunks)` yield nonempty visible output and stop reading at a match. In a gateway, consume **decoded append-only content deltas** inside the upstream SDK's stream context. This lets the caller close the producer on a match. Raw SSE frames, token IDs, cumulative snapshots, and tool-call argument events require their own decoding. The Python API returns bytes and includes Python object overhead. The four-byte and borrowed-output claims apply to the native cursor.

```cpp
#include "cutstream.hpp"

cutstream::Plan stops({"</tool>", "<|im_end|>"});
cutstream::Cursor cursor;
// For each transport delta:
auto out = stops.feed(cursor, "hello </to");
// Write out.prefix, then out.input. At EOF, write stops.finish(cursor).
```

The input span borrows the current chunk. The prefix span and EOF tail borrow the plan. Consume the views before the backing storage expires. Share a plan across threads with one cursor per ordered stream. Reset the cursor before switching plans.

### Use Cutstream from CMake

For a C++ application built with CMake 3.21 or later, add this after defining your `gateway` target. Replace `gateway` with your target name. This fetches a checksum-pinned development checkout and supplies the header path and C++17 compile feature.

```cmake
include(FetchContent)
FetchContent_Declare(cutstream_source
    URL https://codeload.github.com/pgg898200-ship-it/cachepin/tar.gz/b4d5c3913d486ac1cab07e682d845b17ede80b86
    URL_HASH SHA256=6f8aa8d295bed33b1c136d41a0c40a3bcd12869c4f39197d38cc0a39cbcc2c2d
    SOURCE_SUBDIR cutstream)
FetchContent_MakeAvailable(cutstream_source)
target_link_libraries(gateway PRIVATE cutstream::cutstream)
```

For an offline build, vendor the pinned checkout and use `add_subdirectory(path/to/cachepin/cutstream cutstream-build)` before the same `target_link_libraries` call. To share an installation across projects, configure and install from the checkout root:

```sh
cmake -S cutstream -B build-cutstream -DCMAKE_INSTALL_PREFIX="$PWD/cutstream-prefix"
cmake --install build-cutstream
```

Configure the consuming project with `-DCMAKE_PREFIX_PATH=/path/to/cutstream-prefix`. In its CMakeLists.txt, call `find_package(cutstream CONFIG REQUIRED)` and link `cutstream::cutstream`. The prefix can be moved before configuring the consumer. The 0.2.0 source archive includes the CMake project at its root.

### Install the prebuilt Linux wheel

For CPython 3.12 on x86-64 Linux with glibc 2.34 or later, install the verified 0.2.0 wheel directly:

```sh
python -m pip install --no-index --no-deps --only-binary=:all: 'https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/c43325c31644ad448237ec9f7466aca44ceca511/cutstream/release/wheels/pgg_cutstream-0.2.0-cp312-cp312-manylinux_2_34_x86_64.whl#sha256=c2865dc66a1da082776e515712412e14af159b69933df5346000b9af072571df'
```

The URL pins both the release artifact and its SHA-256. The wheel contains the stable 0.2.0 CLI with raw and Ollama generate input. [Build and verification commands](release/wheels/README.md)

### Resolve Cutstream by package name

On standard CPython 3.12 or 3.13 with x86-64 Linux and glibc 2.34 or newer, install the published wheel by name:

```sh
python -m pip install --index-url https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/ --only-binary=:all: pgg-cutstream==0.2.0
```

For a uv project, add `pgg-cutstream==0.2.0` to `project.dependencies` and add these tables to `pyproject.toml`. The named index supplies only Cutstream. Other dependencies keep their configured sources.

```toml
[tool.uv.sources]
pgg-cutstream = { index = "cutstream" }

[[tool.uv.index]]
name = "cutstream"
url = "https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/"
explicit = true
```

Run `uv lock`, then `uv sync --locked`. The index exposes the published wheels and source distribution with their SHA-256 hashes. If pip reports “No matching distribution” for the wheel or for `setuptools>=77`, use the source install below.

### Install from source when no wheel matches

On a host with Python development headers and a C++17 compiler, install the hash-pinned source archive in your virtual environment. The archive URL selects Cutstream. The index supplies its build dependencies inside pip's isolated build environment.

```sh
python -m pip install --index-url https://pypi.org/simple \
  'pgg-cutstream @ https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz#sha256=0ab30eda1873369d934d49fb3556c6472020076d56df8113552681d27f6f1590'
```

Use your normal build-dependency mirror in place of PyPI if it carries the setuptools version required by the archive. On Linux with GCC, set `CC=gcc CXX=g++` if Python's configured compiler is unavailable. The project-only index hosts Cutstream artifacts, so using it as the sole pip index for an isolated source build leaves setuptools unresolved.

### Build a wheel for other hosts

Build the wheel on a machine or container matching the target's CPython version, architecture and system libraries. For Linux with GCC, use a builder with Python development headers, pip, setuptools 77 or newer, and wheel installed. Start in an empty directory:

```sh
set -eu
archive=pgg_cutstream-0.2.0.tar.gz
curl -fsSLo "$archive" "https://pgg-cutstream.tancurl3.chatgpt.site/$archive"
curl -fsSLo 0.2.0.sha256 https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/cutstream-v0.2/cutstream/release/0.2.0.sha256
sha256sum -c 0.2.0.sha256
CC=gcc CXX=g++ python -m pip wheel --no-cache-dir --no-index --no-deps --no-build-isolation --wheel-dir wheelhouse "$archive"
```

Copy the wheelhouse to the matching runtime. In its Python environment:

```sh
python -m pip install --no-index --only-binary=:all: --find-links=wheelhouse pgg-cutstream==0.2.0
printf 'hello </tool>trailing' | cutstream --stop '</tool>'
```

The command prints `hello ` and discards the delimiter and trailing bytes. A locally built Linux wheel may depend on the builder's glibc and C++ runtime. Build separately for each target image and Python ABI.

### Pipe Ollama generation into the CLI

Install the 0.2.0 CLI using the source package or branch above. With a local Ollama server and an already-installed model, pipe its newline-delimited JSON output into Cutstream:

```sh
curl -fsSN http://localhost:11434/api/generate \
  -H 'Content-Type: application/json' \
  -d '{"model":"gemma3","prompt":"Write a greeting, then </end>","stream":true}' |
  cutstream --input-format ollama-generate --stop '</end>'
```

Replace `gemma3` with your local model name. Only `response` text is written to stdout. A stop can span records. A `done: true` record flushes an unfinished stop prefix. If the upstream reports an error or ends before completion, the CLI returns a nonzero status and leaves the pending prefix withheld. A local match ends the reader immediately. This mode targets [Ollama's generate endpoint](https://docs.ollama.com/api/generate).

### Pipe Ollama chat into the CLI (development checkout)

From this repository's root, install the development CLI with `python -m pip install ./cutstream`. For a local model that is already installed:

```sh
curl -fsSN http://localhost:11434/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"model":"gemma3","messages":[{"role":"user","content":"Write a greeting, then </end>"}],"stream":true}' |
  cutstream --input-format ollama-chat --stop '</end>'
```

This mode emits assistant `message.content`. Reasoning and tool-call records can arrive between two pieces of a stop string without breaking the match. Use this pipeline for a text sink. Applications that need to execute tools or retain conversation history should consume those fields separately. The published 0.2.0 CLI supports raw and generate input. [Ollama chat API](https://docs.ollama.com/api/chat)

## What it guarantees

The earliest **ending byte** wins. Among markers ending together, the longest wins, with original index breaking duplicates. Zero markers pass through every byte. An empty marker is rejected. A hit consumes through the delimiter, leaving trailing bytes available to a framing caller. EOF flushes an incomplete marker literally. These byte rules are independent of transport partitioning and preserve arbitrary binary input. A text sink should apply an incremental character decoder to the visible bytes.

The plan removes markers containing an earlier-ending stop. With stops `BC` and `ABCX`, the initial `A` can be emitted immediately because `ABCX` can never win. The remaining Aho–Corasick state identifies the longest suffix that is a prefix of a viable marker. Completing that marker is a witness that the withheld suffix could still be dropped. No longer suffix can be dropped, because it would have to begin a viable marker. This gives the largest irrevocably visible prefix at each feed boundary for the stated policy. The compiled byte-class table trades shared memory and construction time for constant-time transitions. The four-byte figure excludes that shared table.

## Evidence from public SDK fixtures

Three pinned Vercel AI SDK fixtures were replayed at their original content-delta boundaries with four configured ASCII stops. None contained a complete stop. A fixed 17-byte holdback and Cutstream returned identical final content.

| SDK fixture | Nonempty deltas | First visible delta, Cutstream | First visible delta, fixed window |
| --- | ---: | ---: | ---: |
| OpenAI text | 300 | 1 | 5 |
| Azure model router | 4 | 1 | 3 |
| OpenAI refusal | 11 | 1 | 5 |

These are delta positions. The fixtures have no inter-delta wall-clock timing. The byte-window comparator models a buffering policy. [Replay, upstream revision and fixture checksums](evidence/sdk-replay.json)

## Related implementations

vLLM's detokenizer has an output holdback and supports token-aware behaviors including minimum token counts. TurboSpark's StreamingStopMatcher also emits a safe prefix. llm-tokenizer already shares compiled stop rules among decoders. Cutstream targets decoded bytes in a gateway that can reuse its dictionary across many simultaneous streams. Compare stop-order and text-decoding rules before replacing an engine's existing matcher. [vLLM detokenizer](https://docs.vllm.ai/en/stable/api/vllm/v1/engine/detokenizer/) · [TurboSpark](https://docs.rs/turbospark-tokenizer/latest/turbospark_tokenizer/struct.StreamingStopMatcher.html) · [llm-tokenizer](https://docs.rs/llm-tokenizer/latest/llm_tokenizer/stop/struct.StopRules.html)

## Reproduce

The [language-neutral conformance vectors](evidence/conformance.jsonl) specify expected visible bytes, pending bytes, consumed count and selected marker after each feed. Each line is a complete independent case. [Verifier and format](examples/verify_conformance.py)

From this directory, run the native differential suite and the Python integration tests.

```sh
c++ -std=c++17 -O3 -Wall -Wextra -Iinclude tests/test.cpp -o /tmp/cutstream-test
/tmp/cutstream-test
python -m pip install .
python -m unittest discover -s tests -p 'test_python.py'
python examples/verify_conformance.py
python examples/replay_sdk.py
```

For an OpenAI-compatible completions endpoint, run the [SGLang integration example](examples/sglang_completions.py). Its offline mode replays the split-marker case in [SGLang issue 50735](https://github.com/sgl-project/sglang/issues/50735). The issue author submitted an upstream fix; the example shows how to enforce caller-owned stops at the client boundary.

[Adoption evidence](evidence/adoption.md) · MIT licensed. [License](LICENSE)
