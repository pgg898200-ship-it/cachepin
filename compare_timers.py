"""Bound the benefit and extra launches of moving one backup timer earlier."""
import argparse
import csv
import json

if __package__:
    from .bounds import nonnegative, read_pairs
else:
    from bounds import nonnegative, read_pairs


def in_window(duration, left, right):
    """Whether all / any admissible durations lie in (left, right]."""
    possible = left < right and duration.low <= right and (duration.high is None or duration.high > left)
    certain = duration.low > left and duration.high is not None and duration.high <= right
    return certain, possible


def compare(pairs, earlier, later, slo):
    earlier, later, slo = map(nonnegative, (earlier, later, slo))
    if earlier > later:
        raise ValueError("earlier timer must be at or before later timer")
    span = later - earlier
    launches, rescues, savings = [0, 0], [0, 0], [0, 0]
    count = 0
    for p, b in pairs:
        count += 1
        launch_lo, launch_hi = in_window(p, earlier, later)
        launches[0] += launch_lo
        launches[1] += launch_hi
        rescue_lo, rescue_hi = in_window(b, slo - later, slo - earlier)
        rescues[0] += p.low > slo and rescue_lo
        rescues[1] += (p.high is None or p.high > slo) and rescue_hi
        # Response savings are clamp(P - B - earlier, 0, later - earlier).
        if b.high is not None:
            savings[0] += min(span, max(0, p.low - b.high - earlier))
        savings[1] += span if p.high is None else min(span, max(0, p.high - b.low - earlier))
    if not count:
        raise ValueError("trace has no observations")
    return {"requests": count, "earlier_us": earlier, "later_us": later, "slo_us": slo,
            "extra_launches": launches, "misses_prevented": rescues, "sum_response_saved_us": savings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=argparse.FileType("r", encoding="utf-8"), help="observation CSV or - for stdin")
    for name in ("earlier-us", "later-us", "slo-us"):
        parser.add_argument("--" + name, type=nonnegative, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(read_pairs(args.trace), args.earlier_us, args.later_us, args.slo_us), indent=2))
    except (OSError, ValueError, csv.Error) as exc:
        parser.exit(2, f"compare timers: {exc}\n")


if __name__ == "__main__":
    main()
