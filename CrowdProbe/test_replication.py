import hashlib
import json
from pathlib import Path
import unittest

import crowdprobe as cp
import replicate as rep


class ReplicationTests(unittest.TestCase):
    def test_seed_ids_disjoint_and_unique(self):
        self.assertEqual(len(rep.SEED_IDS), 32)
        self.assertFalse(set(rep.SEED_IDS).intersection(range(32)))
        with self.assertRaises(ValueError):
            rep.run([1000, 1000])

    def test_saved_report_matches_frozen_simulator(self):
        report = json.loads(Path(__file__).with_name("replication.json").read_text())
        self.assertEqual(report["simulator_sha256"], hashlib.sha256(Path(cp.__file__).read_bytes()).hexdigest())
        self.assertEqual(report["seed_ids"], list(rep.SEED_IDS))
        for row in report["trials"]:
            for policy in cp.POLICIES:
                order = row[policy]["query_order"]
                self.assertEqual(len(order), rep.BUDGET)
                self.assertEqual(len(set(order)), rep.BUDGET)
                self.assertTrue(all(0 <= index < rep.POOL_SIZE for index in order))

    def test_saved_replication_reproduces(self):
        report = json.loads(Path(__file__).with_name("replication.json").read_text())
        self.assertEqual(rep.run(), report)

    def test_driver_matches_original_on_original_seeds(self):
        original = cp.benchmark(2, rep.POOL_SIZE, rep.BUDGET)
        new = rep.run([0, 1])
        self.assertEqual(original["trials"], new["trials"])
        self.assertEqual(original["means"], new["means"])
        self.assertEqual(original["adaptive_minus_baseline_contacts"], new["adaptive_minus_baseline_contacts"])


if __name__ == "__main__":
    unittest.main()
