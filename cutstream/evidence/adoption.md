# External adoption

As of 2026-11-22, we have verified zero third-party integrations and zero external benchmark reproductions. The public GitHub Actions run belongs to PGG. Replaying Vercel SDK fixtures or comparing upstream code does not imply endorsement or adoption by those projects.

The initial GitHub code searches for `"cutstream.hpp"`, `"from cutstream import Plan"` and `"pgg-cutstream"` excluded the publisher's account and returned no results. Search indexing can lag and private integrations are invisible. Count a public repository only after inspecting a source import, build dependency or invocation. Deduplicate forks, automated mirrors and repeated mentions. Record the URL and date for each confirmed dependency. Track independent benchmark reports separately. CachePin's traffic, forks and stars cover the parent project and cannot be attributed to this component.

## 2026-11-23 — installation and discovery

The [0.1.0 source distribution](https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.1.0.tar.gz) matched the README SHA-256. The [stable branch metadata](https://github.com/pgg898200-ship-it/cachepin/blob/f551be155fbc44bfcb330cb6826d59aca2dd080b/cutstream/pyproject.toml) also identifies 0.1.0. On Linux x86-64 with CPython 3.12.14 and GCC 14.2, the archive produced a cp312 wheel. A clean venv installed the wheel with the index disabled, binary-only selection and nonexistent CC/CXX paths. The installed CLI emitted `hello ` for the README example. The archive's five Python tests and 736,427 native differential checks passed. This is a publisher installation test. Follow the wheelhouse commands in the [install guide](../README.md#install-on-hosts-without-a-compiler) to repeat it.

The preannounced discovery question was “Which tool releases decoded LLM output immediately while withholding a literal stop string split across chunks?” The first returned result, [vLLM's tool parser documentation](https://docs.vllm.ai/en/stable/api/vllm/tool_parsers/hy_v4_tool_parser/), contained no case-insensitive match for Cutstream when checked. This records one inspected discovery result.

GitHub code searches for [the header](https://github.com/search?q=%22cutstream.hpp%22&type=code), [the import](https://github.com/search?q=%22from+cutstream+import+Plan%22&type=code) and [the package name](https://github.com/search?q=%22pgg-cutstream%22&type=code) returned no candidates through the connector, even though the publisher's own code uses those names. The [external package-name issue search](https://github.com/search?q=%22pgg-cutstream%22+-user%3Apgg898200-ship-it&type=issues) also returned no candidates. Verified independent downstream repositories: 0 of the 158 comparison target. Verified repeat integrations: 0. Verified external benchmark reproductions: 0. For measured performance losses, see the [fixed-window and cold-plan comparisons](../README.md#measured-performance).

## 2026-11-24 — interleaved chat completion choices

The [SDK chunk schema](https://github.com/openai/openai-python/blob/main/src/openai/types/chat/chat_completion_chunk.py) assigns each choice an index and an optional finish reason. The gateway fixture now exercises two interleaved choices, an empty usage-style chunk, and a split marker in the selected choice. A second case finishes that choice with an incomplete marker. Run `python -m unittest discover -s tests -p test_python.py` from `cutstream/` after package installation. These are publisher-authored fixtures.

An [external directory listing](https://findsafeskills.com/listings/pgg898200-ship-it--cachepin) surfaced in an exact header/package-name web search. Its Cutstream mention repeats the parent project README. No downstream integration or independent benchmark was evidenced by this listing.

## 2026-11-25 — single-literal JIT comparison

Two publisher-run processes compared PCRE2 10.46 JIT hard partial matching with Cutstream on four single-marker streaming workloads. The ratio of median PCRE2 to Cutstream CPU time ranged from 3.84× to 5.68× across the eight paired measurements. The existing fixed-window bulk loss and cold-plan vLLM loss remain recorded in the [performance summary](../README.md#measured-performance). [Workload, reproduction commands and raw samples](../bench/README.md#single-literal-against-pcre2-jit)

Preannounced discovery question: “How can a gateway stream text immediately without leaking part of a stop string across chunk boundaries?” The first returned page was [Akamai's response-body processing guide](https://techdocs.akamai.com/edgeworkers/docs/process-response-bodies). A case-insensitive page search for Cutstream returned no match. The benchmark repeats above are internal. Verified counts remain 0/158 downstream repositories, 0 repeat integrations and 0 external reproductions.

## 2026-11-26 — bulk loss retest

On the four-start, 256-byte ordinary fixture, the development header took 31.006 CPU ns/feed in two runs versus 91.797 and 94.727 for the baseline. The early-stop fixture still favors the fixed-window comparator (25.146 and 26.611 versus 30.762 and 30.518). These are publisher-run comparisons with exact per-feed differential validation and the same compiler and driver across builds. [Method and all raw samples](../bench/README.md#bulk-chunks-with-four-marker-starts)

## 2026-11-27 — Ollama generate CLI integration

Tested a development wheel offline with the three response-text deltas from [Ollama's pinned Python client test](https://github.com/ollama/ollama-python/blob/29b7d09d10df5e46810af4d7f1742ccd6ae0a290/tests/test_client.py#L410). With local stop `it is`, the CLI wrote `Because ` and exited at the third event. A pipe test observed the safe UTF-8 prefix before sending the next event and confirmed the process exited while stdin was still open. Other cases cover a clean terminal record, errors and truncated input. From the Cutstream directory, install the checkout and run `python -m unittest discover -s tests -p test_python.py`. This publisher-run replay used fixture data without model inference. [Integration and invocation](../README.md#pipe-ollama-generation-into-the-cli)

Preannounced discovery question: “How can a Python gateway apply stop strings to streamed model output without buffering the whole response?” The first result, [Inference Gateway's SDK guide](https://docs.inference-gateway.com/sdks/), contained no case-insensitive match for Cutstream. Public GitHub code searches for the [header](https://github.com/search?q=%22cutstream.hpp%22+-user%3Apgg898200-ship-it&type=code), [Python import](https://github.com/search?q=%22from+cutstream+import+Plan%22+-user%3Apgg898200-ship-it&type=code) and [package name](https://github.com/search?q=%22pgg-cutstream%22+-user%3Apgg898200-ship-it&type=code) found no candidate outside the publisher account. Verified counts remain 0/158 independent downstream repositories, 0 repeat integrations and 0 external benchmark reproductions.

## 2026-11-28 — CMake consumer installation

A separate C++ application used CMake 3.31.6 and GCC 14.2 on Linux x86-64 to fetch the [pinned source revision](https://github.com/pgg898200-ship-it/cachepin/commit/b4d5c3913d486ac1cab07e682d845b17ede80b86) with SHA-256 verification, link `cutstream::cutstream`, and pass all 738,177 native differential checks. Two additional configurations built the same consumer from a vendored checkout and from a relocated installation using `find_package`. Both also passed from an unpacked, locally built source distribution. Reproduce with the [CMake instructions](../README.md#use-cutstream-from-cmake) and `bash tests/test_cmake.sh` in the Cutstream directory. These were publisher-run installation checks. Verified independent downstream repositories remain 0/158, repeat integrations 0 and external benchmark reproductions 0.

## 2026-11-30 — 0.2.0 release verification

The [0.2.0 source package](https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz) includes the Ollama generate CLI, indexed chat-choice adapter, CMake consumer target and bulk scan from the merged branch. Verify the archive with the [release checksum](https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/cutstream-v0.2/cutstream/release/0.2.0.sha256), build a wheel from it, install in a clean venv and run the native and Python suites under “Reproduce” in the README. This is publisher release testing.

Preannounced discovery question: “How can I filter literal stop sequences from Ollama’s streaming output on the command line?” The first result was [Ollama's streaming guide](https://github.com/ollama/ollama/blob/main/docs/capabilities/streaming.mdx). A case-insensitive page search found no Cutstream citation. Publisher-excluded GitHub code searches for the header, import and package name returned no candidates. Verified independent downstream repositories remain 0/158, repeat integrations 0 and external benchmark reproductions 0.

## 2026-12-01 — external workload and bulk-search losses

Two PGG-run processes replayed the [llm-tokenizer 2.0.0 whole-buffer benchmark](https://github.com/smg-project/smg/blob/82c0f1fcd0ec44e29bb5dcb80ede1cd4c7a17eb3/crates/tokenizer/benches/stop_sequence_search.rs) with its two search functions, pinned dependencies and an additional Cutstream implementation. On the upstream five-marker no-match fixture, the winner switched between processes. On the added near-miss fixture, Aho–Corasick beat Cutstream for 5, 20 and 50 markers in both processes. With five markers the simple find loop was fastest. [Reproduction, raw timings and loss cases](../compare/llm-tokenizer/README.md)

GitHub's publisher-excluded code searches for the package, Python import and header returned no external candidates. Verified independent downstream repositories remain 0/158, repeat integrations 0 and external benchmark reproductions 0. The benchmark source is independent; execution was by PGG.

## 2026-12-02 — Ollama chat stream replay

Installed the development wheel in a clean Python 3.12 environment and replayed the three visible text deltas from [Ollama's Python chat client fixture](https://github.com/ollama/ollama-python/blob/29b7d09d10df5e46810af4d7f1742ccd6ae0a290/tests/test_client.py#L103). The chat CLI emitted `I ` when the last two fragments completed the stop `don't know`. Publisher-added thinking and tool-call events containing stop text were interleaved with those fragments. Terminal-record and failure fixtures separately checked flushing and truncated input. Reproduce from the Cutstream directory with `python -m pip install .` and `python -m unittest discover -s tests -p test_python.py`. This was an offline integration test.

Preannounced discovery question: “How do I filter stop strings across streamed Ollama chat messages while keeping reasoning and tool calls separate?” The first returned result was [Ollama's streaming guide](https://github.com/ollama/ollama/blob/main/docs/capabilities/streaming.mdx). A case-insensitive page search found no Cutstream citation. Verified counts remain 0/158 independent downstream repositories, 0 repeat integrations and 0 external benchmark reproductions.

## 2026-12-03 — compiler-free CPython 3.12 installation

Two uncached builds from the checksum-verified public 0.2.0 archive produced identical [CPython 3.12 Linux x86-64 wheels](https://raw.githubusercontent.com/pgg898200-ship-it/cachepin/c43325c31644ad448237ec9f7466aca44ceca511/cutstream/release/wheels/pgg_cutstream-0.2.0-cp312-cp312-manylinux_2_34_x86_64.whl#sha256=c2865dc66a1da082776e515712412e14af159b69933df5346000b9af072571df). Auditwheel 6.4.2 reported compatibility with manylinux_2_34_x86_64. A fresh CPython 3.12.16 venv installed the pinned public URL with pip's package index disabled, binary-only selection and unavailable compiler paths. All 11 Python tests in the stable archive and all 11 conformance cases (34 feeds) passed. Runtime testing used Debian 13 x86-64. [Toolchain, commands and checksum](release/wheels/README.md)

Publisher-excluded code searches for the header, Python import and package name returned no candidates. Verified independent downstream repositories remain 0/158, repeat integrations 0 and external reproductions 0. The installation and repeated builds were performed by PGG.

## 2026-12-04 — package-name resolution

The [Cutstream simple index](https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/pgg-cutstream/) links the existing 0.2.0 wheel and source distribution with their release hashes. Before publication, a local HTTP server served the two index pages. pip 26.2.2 in a fresh CPython 3.12.16 Linux x86-64 venv resolved `pgg-cutstream==0.2.0` with binary-only selection and downloaded the existing public wheel. All 11 stable Python tests and 11 conformance cases (34 feeds) passed. In a separate project with an explicit uv source, uv 0.13.9 recorded both artifact hashes, synced with `--locked --no-build`, and the installed CLI stopped on a split Ollama delimiter. [Consumer configuration](../README.md#resolve-cutstream-by-package-name)

These are publisher-run installs. Publisher-excluded searches for the header, package and Python import yielded no downstream candidates. Verified counts remain 0/158 independent repositories, 0 repeat integrations and 0 external reproductions.

## 2026-12-05 — CPython 3.13 wheel

Before adding the wheel, the [project index](https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/pgg-cutstream/) listed a cp312 binary and the 0.2.0 source archive. Two uncached CPython 3.13.18 builds fetched that archive by package name, and auditwheel produced byte-identical cp313 manylinux_2_34_x86_64 wheels. Separate CPython 3.13.5 and 3.13.18 environments installed the wheel with the index and source builds disabled. On each, all 11 stable Python tests and 11 conformance cases (34 feeds) passed. [Reproduction and checksum](../release/wheels/README.md#cpython-313)

Discovery question announced before searching: “How do I install a streaming stop-string filter for a Python gateway without writing a custom buffer?” A returned [Python gateway streaming lesson](https://labs.chaicode.com/learn/ai-gateway-python/streaming) contained no case-insensitive match for Cutstream. The publisher-excluded GitHub searches for the package, import and header returned no candidates. Verified counts remain 0/158 independent downstream repositories, 0 repeat integrations and 0 external reproductions. PGG ran the installation tests.

## 2026-12-06 — isolated source install on Python 3.10 and 3.11

The [0.2.0 project index](https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/pgg-cutstream/) serves wheels for standard CPython 3.12 and 3.13 on x86-64 Linux. In a clean CPython 3.12 venv, forcing source selection with `pip --isolated install --no-cache-dir --index-url https://pgg898200-ship-it.github.io/cachepin/cutstream/simple/ --no-binary=pgg-cutstream pgg-cutstream==0.2.0` found the archive and failed during isolated build dependency resolution for `setuptools>=77`.

On Linux x86-64, direct installation of the [hash-pinned archive](https://pgg-cutstream.tancurl3.chatgpt.site/pgg_cutstream-0.2.0.tar.gz#sha256=0ab30eda1873369d934d49fb3556c6472020076d56df8113552681d27f6f1590) with PyPI as the build-dependency index succeeded on CPython 3.10.22, 3.11.18 and 3.12.16. Each run used a fresh venv, gcc/g++, pip build isolation and disabled pip caching. Each installed wheel passed all 11 tests from the stable archive and all 11 conformance cases (34 feeds). Reproduce with the [source installation command](../README.md#install-from-source-when-no-wheel-matches), extract the archive, then run `python -m unittest discover -s tests -p test_python.py` and `python examples/verify_conformance.py` from its root using the same venv.

These are publisher-run installs. Public GitHub searches excluding the publisher for the package, header and Python import returned no candidates. Verified counts remain 0/158 independent downstream repositories, 0 repeat integrations and 0 external reproductions.
