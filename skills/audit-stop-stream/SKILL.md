---
name: audit-stop-stream
description: Diagnose a missing or leaked stop string in a streamed chat completion. Replay decoded OpenAI-compatible JSONL chunks locally, preserving chunk boundaries, and identify the first matching byte and trailing content.
---

# Audit streaming stop strings

Use an ordered capture containing one parsed chat-completion chunk per JSONL line for one request. Keep each original content delta intact. For a saved OpenAI-compatible SSE response, [decode its events with the Tapes capture reader](references/tapes.md). The reader handles the selected choice's append-only `delta.content`. It skips role, tool-call and usage-only events. To test gateway-side filtering, capture the stream before that filter. A provider may already have removed its own marker.

## Install Cutstream

Use the project's Python environment. On CPython 3.12 for x86-64 Linux with glibc 2.34 or newer, install the prebuilt 0.2.0 wheel:

```sh
python -m pip install --no-index --no-deps --only-binary=:all: 'https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/c43325c31644ad448237ec9f7466aca44ceca511/cutstream/release/wheels/pgg_cutstream-0.2.0-cp312-cp312-manylinux_2_34_x86_64.whl#sha256=c2865dc66a1da082776e515712412e14af159b69933df5346000b9af072571df'
```

On other hosts with Python 3.10+, Python development headers and a C++17 compiler, build the pinned 0.2.0 source distribution. If Python's configured compiler is unavailable on Linux, select an installed toolchain such as GCC with `CC=gcc CXX=g++` before the command.

```sh
python -m pip install 'https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz#sha256=0ab30eda1873369d934d49fb3556c6472020076d56df8113552681d27f6f1590'
```

## Replay a split stop string

From the project root after a project-level Codex skills installation, run the two captured events below. For another installation layout, set `replay` to the `scripts/replay.py` beside this skill's `SKILL.md`.

```sh
replay=.agents/skills/audit-stop-stream/scripts/replay.py
python "$replay" --choice 0 --stop '</tool>' <<'JSONL'
{"choices":[{"index":0,"delta":{"content":"hello </to"}}]}
{"choices":[{"index":0,"delta":{"content":"ol>tail"}}]}
JSONL
```

The first event emits `hello ` and holds `</to`. The second completes the delimiter and discards the four bytes of `tail`. The final record is:

```json
{"terminal":"stop","marker":"</tool>","line":2,"consumed_bytes_total":13,"ignored_bytes_in_delta":4}
```

For a saved capture, pass each literal stop separately and select the completion choice by its index.

```sh
python "$replay" --choice 0 --stop '</tool>' --stop '<|im_end|>' capture.jsonl
```

Each output line records the bytes visible after a feed and the bytes held for a possible stop, in hex. Compare the concatenated `emitted_hex` fields to the actual gateway output. The terminal stop record identifies the input line, matched marker and total consumed bytes through the delimiter. Any remaining bytes of that input delta are discarded. At EOF an unfinished marker prefix is emitted literally. A complete marker ends the stream immediately, so later chunks remain unread.

Change the second event in the example to `ast` to check a false match. That event releases `</toast` and the replay reaches EOF. For non-text frames or an engine that matches token IDs, keep those semantics separate from this byte-stream replay.

[Replay the gbench GAIA2 test fixture](references/gbench.md) to compare stop positions with a client that tracks reasoning and usage separately.

[Stop ordering, ABI and conformance fixtures](https://github.com/pgg898200-ship-it/cachepin/tree/main/cutstream)
