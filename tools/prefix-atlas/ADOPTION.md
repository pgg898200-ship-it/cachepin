# Adoption evidence

Prefix Atlas shipped on November 22, 2026 as a tool inside CachePin. A downstream integration counts when a public, independently maintained project actually invokes or imports Prefix Atlas, or consumes its published trace format or outputs with an attributable reference. Record each repository once with a link to the use and the date observed. This definition excludes our release, mirrors, test installs and the parent project's existing stars.

| Date checked | Independent integrations verified | Evidence checked |
| --- | ---: | --- |
| 2026-11-22 | 0 | GitHub code search for the CachePin tool path and public web search for the project and CachePin name. Release-day indexing is incomplete. The newly published Hugging Face Space showed zero likes. |

## Public surfaces

- [Interactive calculator on GitHub Pages](https://pgg898200-ship-it.github.io/cachepin/prefix-atlas/)
- [Hugging Face Space](https://huggingface.co/spaces/pgg-engineering/prefix-atlas)
- [Source and benchmarks](https://github.com/pgg898200-ship-it/cachepin/tree/main/tools/prefix-atlas)
- [GitHub issue tracker for bug reports, independent reproductions and workload requests](https://github.com/pgg898200-ship-it/cachepin/issues)

## Compatibility evidence

The project ran its own GuideLLM 0.8.1 integration check, compared 14 serial LRU hit counts with upstream PrefixSim and checked a second access model at 14 capacities with KVSET. These are compatibility measurements made by the publisher. Independent reproduction and use belong in the ledger when observed. The program target remains 158 independent downstream repositories. On 2026-11-23, Horizon Labs reported 162 GitHub repositories using its models across its portfolio. The same report listed 167 on 2026-11-24, 173 on 2026-11-25, 183 on 2026-11-30, 187 on 2026-12-01 and 192 on 2026-12-02. [Horizon report](https://horizon-labs.ai/)

On 2026-11-25 the publisher [tested prompt reuse in llama-cpp-python 0.3.16](trace_sources.md#llamacpp-prompt-reuse) with and without saved states. This is a local engine compatibility check.

On 2026-11-26 the publisher [checked the full Qwen Bailian API trace](trace_sources.md#qwen-bailian-api) against a page-by-page control and counted distinct prefix pages directly from the released hashes. Alibaba supplied the workload. The reproduction was run by PGG.

On 2026-11-28 PGG [replayed seven complete SemiAnalysis Weka sessions](trace_sources.md#weka-claude-code-sessions) and compared the CLI with a page-by-page replay and a preceding-request baseline. SemiAnalysis supplied the public workload.

On 2026-11-30 PGG [tested Alibaba’s complete Qwen Bailian Thinking workload](trace_sources.md#qwen-bailian-thinking) against a preceding-request baseline and a page-by-page LRU control. Alibaba published the trace.

On 2026-12-01 PGG [tested the previously published API cache budget on the full Qwen Bailian interactive-chat trace](trace_sources.md#qwen-bailian-interactive-chat). Alibaba provided the workload. PGG ran the replay and the page-by-page check.
