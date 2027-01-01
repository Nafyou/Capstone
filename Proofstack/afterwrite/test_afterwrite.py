import tempfile
import unittest
from pathlib import Path
from afterwrite import Harness, experiment

class AfterwriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = experiment()["rows"]

    def test_actual_kill(self):
        self.assertTrue(all(v["worker_exit"] == -9 for v in self.result.values()))

    def test_all_metrics(self):
        for strategy, duplicates, missing, unresolved, unseen, confirmed in [
            ("blind_retry",720,0,0,0,1200),
            ("idempotent_retry",480,0,0,0,1200),
            ("evidence_gated",0,120,240,120,960),
        ]:
            m=self.result[strategy]["after_late_receipts"]
            self.assertEqual((m["duplicate_effects"],m["missing_effects"],m["unresolved"],
                              m["unseen_commits"],m["confirmed"]),
                             (duplicates,missing,unresolved,unseen,confirmed))
            self.assertEqual(m["false_success_claims"],0)
            self.assertEqual(m["claimed_complete_with_multiple_effects"],duplicates)

    def test_delayed_delivery_dedup(self):
        g=self.result["evidence_gated"]
        self.assertEqual(g["before_late_receipts"]["confirmed"],840)
        self.assertEqual(g["after_late_receipts"]["confirmed"],960)
        self.assertEqual(g["after_late_receipts"]["distinct_receipts"],960)

    def test_crash_before_vendor_dispatch_is_not_claimed(self):
        # Local journal persisted before send; process may have crashed prior to send.
        # We cannot distinguish this from the unkeyed opaque committed case.
        with tempfile.TemporaryDirectory() as d:
            h=Harness(d, "evidence_gated", 10)
            with h.client:
                h.client.execute("UPDATE actions SET state='uncertain',attempts=1 WHERE id=5")
            h.recover()
            self.assertEqual(h.client.execute("SELECT state FROM actions WHERE id=5").fetchone()[0],"uncertain")
            self.assertEqual(h.vendor.execute("SELECT COUNT(*) FROM effects WHERE action=5").fetchone()[0],0)
            h.close()

    def test_receipt_identity_conflict(self):
        with tempfile.TemporaryDirectory() as d:
            h=Harness(d,"evidence_gated",10)
            h.dispatch(0,"normal")
            receipt=h.client.execute("SELECT receipt FROM actions WHERE id=0").fetchone()[0]
            h.ingest(0,receipt)
            with self.assertRaises(ValueError):
                h.ingest(1,receipt)
            self.assertEqual(h.client.execute("SELECT state FROM actions WHERE id=1").fetchone()[0],"pending")
            h.close()

if __name__=="__main__":
    unittest.main()
