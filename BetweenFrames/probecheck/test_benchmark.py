import unittest
from benchmark import (FAMILIES, HINTS, MODELS, TICKS, active, factor, infer,
                       observe, pairs, pose, score)


class Check(unittest.TestCase):
    def test_same_endpoint_positions_every_case(self):
        for hint in HINTS:
            for offset in FAMILIES['wide']:
                for model in MODELS:
                    self.assertEqual(pose(model, 0, hint+offset), 1)
                    self.assertEqual(pose(model, 1000, hint+offset), 1j)

    def test_geometry_by_all_pairs(self):
        for model in MODELS:
            for t in [0, .235, .236, .5, .764, .765, 1]:
                expected = 480 if model == 'straight' and .236 <= t <= .764 else 0
                self.assertEqual(pairs(factor(model, t)), expected)

    def test_no_evidence(self):
        for z in (1, 1j, .4+.4j, 1.1-.1j, -1):
            self.assertIsNone(infer(z))

    def test_all_interior_grid_samples_distinguish(self):
        for t in TICKS:
            for model in MODELS:
                actual = infer(observe(model, t, 500))
                self.assertEqual(actual, model if 400 < t < 600 else None)

    def test_naive_timing_ties_optimizer(self):
        for hint in HINTS:
            self.assertEqual(active(hint), hint)

    def test_equal_budgets_and_shift(self):
        for family, offsets in FAMILIES.items():
            counts = score(offsets)
            n = len(offsets)*len(HINTS)*2
            for key, c in counts.items():
                self.assertEqual(c['cases'], n*(99 if key == 'uniform' else 1))
                self.assertEqual(c['wrong'], 0)
                self.assertEqual(c['resolved']+c['abstain'], c['cases'])
            self.assertEqual(counts['hint'], counts['maximin'])
            if family == 'aligned':
                self.assertEqual(counts['maximin']['resolved'], 110)
                self.assertEqual(counts['midpoint']['resolved'], 46)
            if family == 'slipped':
                self.assertEqual(counts['maximin']['abstain'], 132)
                self.assertEqual(counts['midpoint']['resolved'], 44)


if __name__ == '__main__':
    unittest.main()
