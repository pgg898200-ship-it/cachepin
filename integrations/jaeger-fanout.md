# Can a hedge timer still rescue an all-of fanout deadline?

Run this check on Jaeger JSON from a primary-only workload when you know the parent waits for all selected children. The adapter preserves each dispatch offset from the parent's start and reports the possible time of the **last required child completion**. Parent processing after that join can take additional time.

Install the wheel for the `racecurve-jaeger` command. It accepts a Jaeger JSON file or `-` for standard input.

## Reproduce an upstream fixture

This example uses Jaeger UI's Apache-2.0 test fixture for overlapping child spans. The fixture supplies primary timings. The 16 µs deadline and backup timers are analysis inputs chosen for this example. After installing the wheel, run the commands below. From a source checkout, `python3 integrations/jaeger_fanout.py` provides the same interface.

```sh
curl -fsSL https://raw.githubusercontent.com/jaegertracing/jaeger-ui/9710621f41b120d513c75e35381fe15f5005bb7e/packages/jaeger-ui/src/components/TracePage/TraceStatistics/tableValuesTestTrace/traceWithThreeShortOverlappingChildren.json -o children.json
echo '94bfc7a188eedae6090e0f4f66966b7540272ff6cae0d155c978ca876e792b68  children.json' | sha256sum -c -
racecurve-jaeger children.json --parent-operation send --deadline-us 16 --delay-us 0 3 4 6 12
```

The three children start at 3, 9 and 13 µs and run for 12, 8 and 6 µs. Timing them from a common zero would put the primary-only join at 12 µs, inside the deadline. The timestamps put it at 19 µs. The parent itself ends at 36 µs. [Upstream fixture](https://github.com/jaegertracing/jaeger-ui/blob/9710621f41b120d513c75e35381fe15f5005bb7e/packages/jaeger-ui/src/components/TracePage/TraceStatistics/tableValuesTestTrace/traceWithThreeShortOverlappingChildren.json) · [Upstream license](https://github.com/jaegertracing/jaeger-ui/blob/9710621f41b120d513c75e35381fe15f5005bb7e/LICENSE)

| Policy | Backups launched | Earliest possible join | Latest possible join | 16 µs join deadline |
| --- | ---: | ---: | ---: | --- |
| Primary only | 0 | 19 µs | 19 µs | Miss |
| Launch immediately | 3 | 13 µs | 19 µs | Uncertain |
| Wait 3 µs | 3 | 16 µs | 19 µs | Uncertain |
| Wait 4 µs | 3 | 17 µs | 19 µs | Miss |
| Wait 6 µs | 2 | 19 µs | 19 µs | Miss |

At 4 µs even a zero-duration backup for the last child could finish only at 17 µs. At 3 µs the deadline is attainable if the unknown backups are fast enough. At 6 µs the last primary finishes exactly at its timer, suppressing that backup.

## Use your own traces

Pass a single Jaeger trace or a query response containing multiple traces in `data`. Each matching parent span defines one group. By default all direct CHILD_OF spans are included. Repeat `--child-operation NAME` to select particular direct child operations. Verify that these spans represent all the required leaf calls, their completions are usable primary responses, and their clocks are comparable. A CHILD_OF reference alone does not establish that the parent waits for a child. Partial traces, fire-and-forget work, already hedged requests, and failed or canceled primaries do not supply this input contract. For a canceled attempt use the [observation-status workflow](../BOUNDS.md).

At offset o and primary duration p, a leaf completes at o + min(p, d + b) for backup delay d and unknown nonnegative backup duration b. A backup launches if p > d. Taking the maximum over required siblings gives the join. An instantaneous backup on every leaf gives the earliest endpoint. Sufficiently slow backups give the primary-only endpoint. Both are attainable under fixed primary service and dispatch offsets, with no load feedback. If finishing one child earlier would advance a later child's dispatch, the recorded schedule needs a dependency model before applying this calculation.

The JSON reports the launch count across leaves, lower and upper miss counts across groups, and the sum of join times across groups. A completion exactly on the deadline meets it. These are bounds for the supplied trace. No alternative policy was deployed in the Jaeger fixture.
