# Replay the GAIA2 client-side stop test

The [gbench GAIA2 test](https://github.com/google-deepmind/gbench/blob/56b6a388cdc9b1e49fb4712252426aaca90818ef/tests/test_gaia2_toolbench_content_rejections_and_stop.py#L117-L132) uses six OpenAI-compatible chat chunks. One contains `Observation:` in its reasoning field. Three later content deltas split `<end_action>` across their boundaries. This example compares where the gbench reader and Cutstream recognize that stop.

From the gbench checkout at `56b6a388cdc9b1e49fb4712252426aaca90818ef`, install the test dependencies with `python -m pip install -e . pytest pytest-asyncio` in a fresh environment. Install the skill in this checkout and install Cutstream as described in [the skill guide](../SKILL.md).

In `test_the_stream_is_read_until_the_answer_holds_a_stop_sequence`, insert these lines immediately before `out = GRUN.read_stream(chunks, STOPS)`. This writes the six test messages to a local file and restores the iterator for the original assertions.

```python
    fixture = list(chunks)
    with open("gaia2-stop.jsonl", "w", encoding="utf-8") as capture:
        for chunk in fixture:
            print(json.dumps(chunk), file=capture)
    chunks = iter(fixture)
```

Run the upstream test, then replay the resulting capture from the same directory:

```sh
python -m pytest -q tests/test_gaia2_toolbench_content_rejections_and_stop.py::test_the_stream_is_read_until_the_answer_holds_a_stop_sequence
python .agents/skills/audit-stop-stream/scripts/replay.py --choice 0 \
  --stop '<end_action>' --stop 'Observation:' gaia2-stop.jsonl
```

Both readers detect `<end_action>` on line 5 and leave line 6 unread. The gbench test retains the entire terminal content delta for its own accounting. Cutstream emits the visible bytes `Thought: t\nAction:\n{}` (where `\n` denotes a newline), consumes 33 content bytes through the stop and discards the 21 bytes after it in that delta. The reasoning-only marker on line 2 produces no visible bytes. Expected final replay record:

```json
{"terminal":"stop","marker":"<end_action>","line":5,"consumed_bytes_total":33,"ignored_bytes_in_delta":21}
```
