"""Replay an all-of join of primary spans, retaining parent-relative dispatch offsets."""
import argparse
import json


def nonnegative(value):
    if type(value) is not int or value < 0:
        raise ValueError("expected nonnegative integer microseconds")
    return value


def child_interval(parent_start, parent_duration, child_start, child_duration):
    offset = child_start - parent_start
    if offset < 0 or offset + child_duration > parent_duration:
        raise ValueError("child extends outside its parent; check clocks and join semantics")
    return offset, child_duration


def groups_from(export, parent_operation, child_operations=()):
    if export.get("errors"):
        raise ValueError("Jaeger returned trace errors")
    traces = export["data"] if "data" in export else [export]
    seen = set()
    groups = []
    for trace in traces:
        trace_id = trace["traceID"]
        if trace_id in seen:
            raise ValueError("duplicate trace")
        seen.add(trace_id)
        spans = trace["spans"]
        ids = {s["spanID"] for s in spans}
        if len(ids) != len(spans) or any(s["traceID"] != trace_id for s in spans):
            raise ValueError("ambiguous span or trace ID")
        parents = {s["spanID"]: s for s in spans if s["operationName"] == parent_operation}
        children = {pid: [] for pid in parents}
        for span in spans:
            if child_operations and span["operationName"] not in child_operations:
                continue
            refs = [r for r in span["references"] if r["refType"] == "CHILD_OF"]
            matches = [r["spanID"] for r in refs if r["traceID"] == trace_id and r["spanID"] in parents]
            if not matches:
                continue
            if len(refs) != 1:
                raise ValueError("selected child has ambiguous parentage")
            pid = matches[0]
            parent = parents[pid]
            children[pid].append(child_interval(
                nonnegative(parent["startTime"]), nonnegative(parent["duration"]),
                nonnegative(span["startTime"]), nonnegative(span["duration"])))
        for pid, group in children.items():
            if not group:
                raise ValueError(f"parent {pid} has no selected direct children")
            groups.append(group)
    if not groups:
        raise ValueError("no matching parent operation")
    return groups


def replay(groups, deadline, delay, *, unit="us"):
    earliest_sum = primary_sum = possible_misses = certain_misses = launches = 0
    for group in groups:
        # A zero-duration backup is the attainable lower endpoint. An
        # arbitrarily slow backup leaves the observed primary completion intact.
        earliest = max(start + min(primary, delay) for start, primary in group)
        primary_join = max(start + primary for start, primary in group)
        launches += sum(primary > delay for _, primary in group)
        earliest_sum += earliest
        primary_sum += primary_join
        certain_misses += earliest > deadline
        possible_misses += primary_join > deadline
    return {f"delay_{unit}": delay, "backup_launches": launches,
            "join_misses": [certain_misses, possible_misses],
            f"sum_join_{unit}": [earliest_sum, primary_sum]}


def report(groups, deadline, delays, *, unit="us"):
    joins = [max(t + p for t, p in group) for group in groups]
    return {"groups": len(groups), "leaves": sum(map(len, groups)),
            "primary_only": {"join_misses": sum(t > deadline for t in joins),
                             f"sum_join_{unit}": sum(joins), "backup_launches": 0},
            "queries": [replay(groups, deadline, delay, unit=unit) for delay in delays]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=argparse.FileType("r", encoding="utf-8"), help="file or - for stdin: Jaeger JSON trace or query response")
    parser.add_argument("--parent-operation", required=True)
    parser.add_argument("--child-operation", action="append", default=[],
                        help="include this direct child operation; default includes all")
    parser.add_argument("--deadline-us", type=int, required=True)
    parser.add_argument("--delay-us", type=int, nargs="+", required=True)
    args = parser.parse_args()
    try:
        nonnegative(args.deadline_us)
        for delay in args.delay_us:
            nonnegative(delay)
        groups = groups_from(json.load(args.trace), args.parent_operation, args.child_operation)
        print(json.dumps(report(groups, args.deadline_us, args.delay_us), indent=2))
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.exit(2, f"jaeger fanout: {exc}\n")


if __name__ == "__main__":
    main()
