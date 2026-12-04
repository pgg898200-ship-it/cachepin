# Audit a stop in a Tapes wire capture

Tapes keeps the original HTTP response bytes alongside its reduced turn. To locate where a client-side marker crossed two deltas, start with a complete saved OpenAI-compatible Chat Completions SSE body ending in `[DONE]`. The reduced answer has already joined the deltas. [Tapes capture modes](https://github.com/papercomputeco/tapes/blob/0f3d19b360e6b7c010fe045712e6527627edeedb/docs/cli.md#proving-the-capture-ratchet)

## Replay the upstream fixture

The Tapes capture tests include a hand-crafted DeepSeek wire response with reasoning, text, tool calls, usage and a keep-alive comment. The commands below read that fixture with the same Go SSE reader used by the Tapes reducer. They run locally with Go 1.27.3 or newer, Git, Node.js/npm and Python. [Fixture and provenance](https://github.com/papercomputeco/tapes/tree/0f3d19b360e6b7c010fe045712e6527627edeedb/pkg/capture/fixtures/openai_chat)

```sh
git clone https://github.com/papercomputeco/tapes.git
cd tapes
git checkout --detach 0f3d19b360e6b7c010fe045712e6527627edeedb
npx --yes skills add pgg898200-ship-it/cachepin --skill audit-stop-stream -a codex -y
python -m venv .venv
. .venv/bin/activate
```

[Install Cutstream in the active environment](../SKILL.md#install-cutstream). From the Tapes checkout, run the decoder and replay:

```sh
skill=.agents/skills/audit-stop-stream
wire=pkg/capture/fixtures/openai_chat/deepseek_stream.sse
go run "$skill/scripts/tapes_sse.go" < "$wire" > capture.jsonl &&
  python "$skill/scripts/replay.py" --choice 0 --stop 'check the' capture.jsonl
```

The decoder writes one JSON object per data event. The shell starts the replay only after decoding succeeds, so a truncated capture or malformed JSON stops the command before it reports a match. The resulting replay line numbers count JSON events, including events with only reasoning or tool calls. The fixture produces 16 JSON events. We chose `check the` as a diagnostic marker spanning events 8 and 9.

| Event | Content delta | Visible output | What happened |
| ---: | --- | --- | --- |
| 8 | `Let me check` | `Let me ` | Held the five bytes of `check`. |
| 9 | ` the weather` | Empty | Matched after the first four bytes. The eight bytes of ` weather` remained in that delta. |

The terminal record reports 16 content bytes consumed and 8 ignored in event 9. To inspect another turn, set `wire` to a complete saved SSE body and choose the literal marker used by your application. The audit covers decoded assistant text for the selected choice. Summary exports cannot recover the original chunk boundaries.
