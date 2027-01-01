import json
from pathlib import Path
import unittest

import crowdprobe as cp
from replay import cases


class MotionTests(unittest.TestCase):
    def test_closest_approach_between_samples(self):
        self.assertAlmostEqual(cp.separation(-1, 0, 20, 0, 0.1), -cp.RADII)
        self.assertAlmostEqual(cp.separation(1, 0, 0, 0, 0.1), 0.4)
        self.assertAlmostEqual(cp.separation(1, 0, -1, 0, 0.1), 0.3)

    def test_cruising(self):
        trace = []
        r = cp.simulate(cp.Scene(-2, -2, 2.6, 1.1, 1.4), trace)
        self.assertEqual(r.elapsed, cp.GOAL / cp.CRUISE)
        self.assertEqual(r.stops, 0)
        self.assertAlmostEqual(r.clearance, r.cruise_clearance)
        self.assertTrue(r.reached)
        self.assertAlmostEqual(trace[-1][1], cp.GOAL)

    def test_counterfactual(self):
        r = cp.simulate(cp.Scene(0.9, -2, 2.6, 1.1, 1.4))
        self.assertTrue(r.buffered_stop)
        self.assertGreater(r.clearance, r.cruise_clearance)

    def test_visibility_intervention(self):
        a, b, c = cases()
        self.assertLess(a["result"]["clearance"], 0)
        self.assertGreater(b["result"]["clearance"], 0)
        self.assertGreater(c["result"]["clearance"], 0.2)

    def test_replay_matches_generated_traces(self):
        root = Path(__file__).resolve().parent
        page = (root / "player.html.in").read_text(encoding="utf-8")
        data = json.dumps(list(cases()), separators=(",", ":"))
        self.assertEqual((root / "replay.html").read_text(encoding="utf-8"),
                         page.replace("/*CASES*/", data))


class SearchTests(unittest.TestCase):
    def test_budget_and_label_access(self):
        points = cp.pool(22, 48)
        for policy in cp.POLICIES:
            calls = []

            def evaluate(i):
                self.assertNotIn(i, calls)
                calls.append(i)
                return cp.simulate(cp.Scene.from_unit(points[i]))

            results = cp.search(points, policy, 12, evaluate, 22)
            self.assertEqual(calls, list(results))
            self.assertEqual(len(calls), 12)

    def test_infeasible_budget(self):
        with self.assertRaises(ValueError):
            cp.search(cp.pool(1, 3), "adaptive", 4, None, 1)

    def test_censoring(self):
        scene = cp.Scene(-2, -2, 2.6, 1.1, 1.4)
        row = cp.metrics({0: cp.simulate(scene)})
        self.assertEqual(row["first_or_budget_plus_one"], 2)
        self.assertEqual(row["any_contact"], 0)

    def test_shared_warmup_and_reproducibility(self):
        report = cp.benchmark(2, 40, 16)
        self.assertEqual(report, cp.benchmark(2, 40, 16))
        for row in report["trials"]:
            self.assertEqual(row["adaptive"]["query_order"][:7], row["fixed"]["query_order"][:7])

    def test_all_policies_agree_at_full_budget(self):
        report = cp.benchmark(3, 18, 18)
        for row in report["trials"]:
            self.assertEqual(len({r["contacts"] for r in row.values()}), 1)
            self.assertEqual(len({r["min_gap_m"] for r in row.values()}), 1)


if __name__ == "__main__":
    unittest.main()
