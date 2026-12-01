"""Enumerate all admissible small completions and verify sharp paired differences."""
import itertools
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bounds import Duration
from compare_timers import compare


class PairedTests(unittest.TestCase):
    def test_sharp_endpoints(self):
        ranges = [Duration(0, 0), Duration(0, 2), Duration(1, 3), Duration(2, None), Duration(0, None)]
        for p, b in itertools.product(ranges, repeat=2):
            # 10 suffices to reach every extreme for these small timers and lower endpoints.
            values = list(itertools.product(range(p.low, 1 + (10 if p.high is None else p.high)),
                                            range(b.low, 1 + (10 if b.high is None else b.high))))
            for early, late in itertools.combinations_with_replacement(range(4), 2):
                for slo in range(5):
                    result = compare([(p, b)], early, late, slo)
                    direct = []
                    for a, h in values:
                        fast, slow = min(a, early + h), min(a, late + h)
                        direct.append((int(early < a <= late), int(fast <= slo < slow), slow - fast))
                    for key, column in zip(("extra_launches", "misses_prevented", "sum_response_saved_us"), zip(*direct)):
                        self.assertEqual(result[key], [min(column), max(column)])

    def test_unbounded_large_delays(self):
        obs = (Duration(0, None), Duration(0, None))
        result = compare([obs, obs], 0, 10**50, 1)
        self.assertEqual(result["sum_response_saved_us"], [0, 2 * 10**50])
        with self.assertRaises(ValueError):
            compare([obs], 2, 1, 10)


if __name__ == "__main__":
    unittest.main()
