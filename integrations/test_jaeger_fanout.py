import itertools
import unittest

from jaeger_fanout import groups_from, replay


class FanoutTests(unittest.TestCase):
    def test_endpoints_match_enumerated_backups(self):
        groups = [[(0, 0), (2, 3)], [(4, 3)]]
        for deadline, delay in itertools.product(range(9), range(5)):
            sums, misses = [], []
            for backups in itertools.product(range(5), repeat=3):
                times = iter(backups)
                joins = [max(t + min(p, delay + next(times)) for t, p in g) for g in groups]
                sums.append(sum(joins))
                misses.append(sum(j > deadline for j in joins))
            result = replay(groups, deadline, delay)
            self.assertEqual(result["sum_join_us"], [min(sums), max(sums)])
            self.assertEqual(result["join_misses"], [min(misses), max(misses)])
            self.assertEqual(result["backup_launches"], sum(p > delay for g in groups for _, p in g))

    def test_parent_matching_filters_and_clock_check(self):
        root = dict(traceID="t", spanID="1", operationName="parent", startTime=5, duration=20, references=[])
        child = dict(root, spanID="2", operationName="child", startTime=9, duration=4,
                     references=[dict(refType="CHILD_OF", traceID="t", spanID="1")])
        trace = dict(traceID="t", spans=[root, child, dict(child, spanID="3", operationName="other")])
        self.assertEqual(groups_from({"data": [trace]}, "parent", ["child"]), [[(4, 4)]])
        with self.assertRaises(ValueError):
            groups_from(trace, "parent", ["absent"])
        child["duration"] = 17
        with self.assertRaisesRegex(ValueError, "outside"):
            groups_from(trace, "parent")
