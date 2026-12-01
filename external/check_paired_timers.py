"""Audit paired timer contrasts against independent subtraction and complete GPUHedge rows."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import urlopen

from moss import SHA256, SLO, URL, pairs_from

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bounds import Bounds, from_race
from compare_timers import compare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="offline copy of the pinned upstream JSONL")
    args = parser.parse_args()
    if args.source:
        data = args.source.read_bytes()
    else:
        with urlopen(URL, timeout=30) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != SHA256:
        parser.error("trace checksum mismatch")
    pairs = pairs_from(data)[18:]
    logged = 10_000_000
    observations = []
    for p, b in pairs:
        t = min(p, logged + b)
        observations.append(from_race("primary" if p == t else "backup", t, logged))
    bounds = Bounds(observations, SLO)
    for early, late in [(0, logged), (10_000_000, 20_000_000), (20_000_000, 30_000_000),
                        (116_100_000, 121_700_000)]:
        result = compare(observations, early, late, SLO)
        first, second = bounds.query(early), bounds.query(late)
        fast = [min(p, early + b) for p, b in pairs]
        slow = [min(p, late + b) for p, b in pairs]
        exact = dict(extra_launches=sum(early < p <= late for p, _ in pairs),
                     misses_prevented=sum(f <= SLO < s for f, s in zip(fast, slow)),
                     sum_response_saved_us=sum(slow) - sum(fast))
        separate = {}
        for key, field in [('extra_launches', 'backup_launches'), ('misses_prevented', 'slo_misses'),
                           ('sum_response_saved_us', 'sum_response_us')]:
            high, low = (first, second) if key == 'extra_launches' else (second, first)
            # Strengthen marginal subtraction by the known sign and maximum change.
            cap = len(pairs) * (late - early) if key == 'sum_response_saved_us' else len(pairs)
            if key == "misses_prevented" and early > SLO:
                cap = 0
            separate[key] = [max(0, high[field][0] - low[field][1]), min(cap, high[field][1] - low[field][0])]
            a, b = result[key]
            if not separate[key][0] <= a <= exact[key] <= b <= separate[key][1]:
                raise ValueError(f"paired, complete and separate results disagree for {key}")
        print(json.dumps(dict(paired=result, separate=separate, complete=exact)))


if __name__ == "__main__":
    main()
