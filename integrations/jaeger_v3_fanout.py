"""Bound all-of joins in Jaeger v3 GetTrace or OTLP JSON using integer nanoseconds."""
import argparse
import json
from collections import defaultdict

if __package__:
    from .jaeger_fanout import child_interval, report
    from .otlp import identifier, timestamp
else:
    from jaeger_fanout import child_interval, report
    from otlp import identifier, timestamp


def groups_from(export, parent_operation, child_operations=()):
    if "error" in export or export.get("errors"):
        raise ValueError("trace response contains errors")
    payload = export.get("result", export)
    traces = defaultdict(dict)
    for resource in payload["resourceSpans"]:
        for scope in resource.get("scopeSpans", []):
            for span in scope.get("spans", []):
                trace = traces[identifier(span["traceId"], 32)]
                span_id = identifier(span["spanId"], 16)
                if span_id in trace:
                    raise ValueError(f"duplicate span {span_id} in trace")
                trace[span_id] = span

    groups = []
    for spans in traces.values():
        parents = {key: [] for key, span in spans.items() if span["name"] == parent_operation}
        for child in spans.values():
            parent_id = child.get("parentSpanId")
            if not parent_id or parent_id == "0" * 16:
                continue
            parent_id = identifier(parent_id, 16)
            if parent_id not in parents or (child_operations and child["name"] not in child_operations):
                continue
            parent = spans[parent_id]
            if child is parent:
                raise ValueError("selected span is its own parent")
            parent_start, parent_duration = interval(parent)
            start, duration = interval(child)
            parents[parent_id].append(child_interval(parent_start, parent_duration, start, duration))
        for key, group in parents.items():
            if not group:
                raise ValueError(f"parent {key} has no selected direct children")
            groups.append(group)
    if not groups:
        raise ValueError("no matching parent operation")
    return groups


def interval(span):
    start = timestamp(span["startTimeUnixNano"])
    end = timestamp(span["endTimeUnixNano"])
    if end < start:
        raise ValueError("span ends before it starts")
    return start, end - start


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=argparse.FileType("r", encoding="utf-8"), help="JSON file or - for stdin")
    parser.add_argument("--parent-operation", required=True)
    parser.add_argument("--child-operation", action="append", default=[], help="select a direct child name; repeatable")
    parser.add_argument("--deadline-ns", type=int, required=True)
    parser.add_argument("--delay-ns", type=int, nargs="+", required=True)
    args = parser.parse_args()
    if min(args.deadline_ns, *args.delay_ns) < 0:
        parser.error("deadline and delays must be nonnegative integer nanoseconds")
    try:
        groups = groups_from(json.load(args.trace), args.parent_operation, args.child_operation)
        print(json.dumps(report(groups, args.deadline_ns, args.delay_ns, unit="ns"), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.exit(2, f"Jaeger v3 fanout: {exc}\n")


if __name__ == "__main__":
    main()
