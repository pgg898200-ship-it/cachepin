import itertools
import unittest

from jaeger_fanout import groups_from, replay, report
from jaeger_v3_fanout import groups_from as v3_groups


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


class V3FanoutTests(unittest.TestCase):
    def setUp(self):
        # Adjacent nanoseconds at this epoch collapse to the same float.
        epoch = 1786934400000000001
        self.root = dict(traceId="a" * 32, spanId="1" * 16, name="join",
                         startTimeUnixNano=str(epoch), endTimeUnixNano=str(epoch + 999))
        self.child = dict(self.root, spanId="2" * 16, parentSpanId="1" * 16,
                          name="call", startTimeUnixNano=str(epoch + 101), endTimeUnixNano=str(epoch + 302))

    def payload(self, *spans):
        return {"resourceSpans": [{"scopeSpans": [{"spans": [s]}]} for s in spans]}

    def test_ns_deadline_and_cross_resource_parent(self):
        payload = self.payload(self.child, self.root)
        for export in [payload, {"result": payload}]:
            groups = v3_groups(export, "join", ["call"])
            self.assertEqual(groups, [[(101, 201)]])
            result = report(groups, 301, [200, 201], unit="ns")
            self.assertEqual(result["primary_only"]["sum_join_ns"], 302)
            self.assertEqual(result["queries"], [
                dict(delay_ns=200, backup_launches=1, join_misses=[0, 1], sum_join_ns=[301, 302]),
                dict(delay_ns=201, backup_launches=0, join_misses=[1, 1], sum_join_ns=[302, 302])])

    def test_parent_id_is_local_to_trace(self):
        other = dict(self.child, traceId="b" * 32)
        self.assertEqual(v3_groups(self.payload(self.root, self.child, other), "join"), [[(101, 201)]])
        with self.assertRaisesRegex(ValueError, "no selected"):
            v3_groups(self.payload(self.root, other), "join")

    def test_ambiguous_or_invalid_times(self):
        for child, message in [(self.root, "duplicate span"),
                               (dict(self.child, endTimeUnixNano="1"), "ends before"),
                               (dict(self.child, startTimeUnixNano=1.1), "nanoseconds"),
                               (dict(self.child, endTimeUnixNano=str(2**64)), "uint64"),
                               (dict(self.child, startTimeUnixNano="1"), "outside")]:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                v3_groups(self.payload(self.root, child), "join")
