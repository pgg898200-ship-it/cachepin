"""Compare indexed winner-log bounds with a batched NumPy replay on measured traces."""
import argparse
import csv
import hashlib
import json
import platform
import statistics
import sys
from pathlib import Path
from time import perf_counter_ns
from urllib.request import urlopen

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "external"))
from bounds import Bounds, from_race
from moss import SHA256, URL, pairs_from


def masked(pairs, delay):
    observations = []
    for p, b in pairs:
        elapsed = min(p, delay + b)
        observations.append(from_race("primary" if elapsed == p else "backup", elapsed, delay))
    return observations


def arrays(observations):
    return np.array([(a.low, b.low, np.inf if a.high is None else a.high,
                      np.inf if b.high is None else b.high) for a, b in observations]).T.copy()


def scan(columns, slo, delays):
    # Both endpoints are evaluated over every row. Chunk the delay dimension
    # to bound temporary storage. The fixtures' finite sums fit exactly in f64.
    output = np.empty((len(delays), 6))
    for start in range(0, len(delays), 128):
        batch = delays[start:start + 128, None]
        dest = output[start:start + len(batch)]
        for side in (0, 1):
            p, b = columns[2 * side:2 * side + 2]
            end = np.minimum(p, batch + b)
            dest[:, side] = (p > batch).sum(axis=1)
            dest[:, 2 + side] = (end > slo).sum(axis=1)
            dest[:, 4 + side] = end.sum(axis=1)
    return output


class SortedEndpoint:
    """Batch exact sums via primary savings max(p-b-d, 0) on finite primaries."""
    def __init__(self, p, b, slo):
        finite = np.isfinite(p)
        gains = np.maximum(p[finite] - b[finite], 0)
        self.gains = np.sort(gains[gains > 0])
        self.prefix = np.concatenate(([0], np.cumsum(self.gains)))
        self.base = p[finite].sum() + b[~finite].sum()
        self.unbounded_primaries = (~finite).sum()
        self.primaries = np.sort(p)
        self.late_backups = np.sort(b[p > slo])

    def query(self, slo, delays):
        cut = self.gains.searchsorted(delays, side="right")
        saved = self.prefix[-1] - self.prefix[cut] - (len(self.gains) - cut) * delays
        return (len(self.primaries) - self.primaries.searchsorted(delays, side="right"),
                len(self.late_backups) - self.late_backups.searchsorted(slo - delays, side="right"),
                self.base + self.unbounded_primaries * delays - saved)


def sorted_index(columns, slo):
    return [SortedEndpoint(*columns[i:i + 2], slo) for i in (0, 2)]


def sorted_query(index, slo, delays):
    lo, hi = (side.query(slo, delays) for side in index)
    return np.column_stack([value for pair in zip(lo, hi) for value in pair])


def audit(indexed, direct):
    fields = ("backup_launches", "slo_misses", "sum_response_us")
    actual = [[v for field in fields for v in row[field]] for row in indexed]
    np.testing.assert_array_equal(actual, direct)


def benchmark(pairs, old_delay, slo, repeats):
    observations = masked(pairs, old_delay)
    warm_index = Bounds(observations, slo)
    warm_array = arrays(observations)
    warm_sorted = sorted_index(warm_array, slo)
    report = []
    for count in (1, 16, 256, 1024):
        delays = [old_delay] if count == 1 else [i * slo // (count - 1) for i in range(count)]
        grid = np.array(delays)
        def query(index):
            return [index.query(d) for d in delays]

        methods = {
            "index_build_query": lambda: query(Bounds(observations, slo)),
            "numpy_build_scan": lambda: scan(arrays(observations), slo, grid),
            "sorted_build_query": lambda: sorted_query(sorted_index(arrays(observations), slo), slo, grid),
            "sorted_query": lambda: sorted_query(warm_sorted, slo, grid),
            "index_query": lambda: query(warm_index),
            "numpy_scan": lambda: scan(warm_array, slo, grid),
        }
        expected = methods["numpy_scan"]()
        audit(methods["index_build_query"](), expected)
        names = list(methods)
        times = {k: [] for k in names}
        for rep in range(repeats + 1):
            for j in range(len(names)):
                name = names[(rep + j) % len(names)]
                start = perf_counter_ns()
                out = methods[name]()
                elapsed = perf_counter_ns() - start
                if name.startswith("index"):
                    audit(out, expected)
                else:
                    np.testing.assert_array_equal(out, expected)
                del out
                if rep:
                    times[name].append(elapsed)
        report.append({"delays": count, "median_us": {k: statistics.median(v) / 1000 for k, v in times.items()},
                       "samples_ns": times})
    return {"requests": len(pairs), "observed_timer_us": old_delay, "deadline_us": slo, "grids": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--moss", type=Path, help="local copy of pinned GPUHedge JSONL")
    parser.add_argument("--repeats", default=18, type=int)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    if args.moss:
        data = args.moss.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        parser.error("GPUHedge source checksum mismatch")
    moss = pairs_from(data)
    if len(moss) != 54:
        parser.error("expected 54 chronological GPUHedge pairs")
    loopback = ROOT / "examples/loopback.csv"
    with loopback.open() as stream:
        pairs = [(int(row["primary_us"]), int(row["backup_us"])) for row in csv.DictReader(stream)]
    print(json.dumps({"platform": platform.platform(), "python": platform.python_version(),
                      "numpy": np.__version__, "moss_sha256": SHA256,
                      "loopback_sha256": hashlib.sha256(loopback.read_bytes()).hexdigest(),
                      "moss_holdout": benchmark(moss[18:], 10_000_000, 60_000_000, args.repeats),
                      "loopback": benchmark(pairs, 1177, 6000, args.repeats)}, indent=2))


if __name__ == "__main__":
    main()
