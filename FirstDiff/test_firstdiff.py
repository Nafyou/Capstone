import unittest
import subprocess
import sys
import tempfile
from pathlib import Path
from firstdiff import FIXTURE,audit,stress

class Proof(unittest.TestCase):
    def test_wrong_decoder_only(self):
        actual=audit(FIXTURE,(0,2),(0,1))
        self.assertEqual(actual["stages"][-1]["observed"],[22,5])
        self.assertEqual(actual["first_difference"],"decode state")
        self.assertFalse(actual["endpoint_match"])
    def test_cancelling_error(self):
        actual=audit(FIXTURE,(0,1),(0,1))
        self.assertEqual(actual["stages"][1]["observed"],[2,41])
        self.assertTrue(actual["endpoint_match"])
        self.assertEqual(actual["first_difference"],"encode state")
        self.assertEqual(actual["status"],"mismatch")
    def test_control(self):
        actual=audit(FIXTURE,(0,2),(0,2))
        self.assertEqual(actual["status"],"pass")
        self.assertIsNone(actual["first_difference"])
    def test_missing_semantics(self):
        self.assertEqual(audit({**FIXTURE,"units":{}},(0,2),(0,1))["status"],"unknown")
    def test_coincident_numbers_still_semantic_mismatch(self):
        f={**FIXTURE,"state":{**FIXTURE["state"],"j0.vel":40}}
        r=audit(f,(0,2),(0,1))
        stage=r["stages"][2]
        self.assertEqual(stage["expected"],stage["observed"])
        self.assertNotEqual(stage["expected_names"],stage["observed_names"])
        self.assertNotEqual(stage["expected_units"],stage["observed_units"])
        self.assertFalse(stage["match"])
        self.assertTrue(r["endpoint_match"])
    def test_invalid_inputs_unknown(self):
        for f in [None,{}, {**FIXTURE,"order":[[],1]}, {**FIXTURE,"state":{**FIXTURE["state"],"j0.pos":float("nan")}}, {**FIXTURE,"units":{**FIXTURE["units"],"j0.vel":None}}]:
            self.assertEqual(audit(f,(0,2),(0,1))["status"],"unknown")
        for indices in [None,(-1,2),(0,4),(True,2),(0,2,3),(0,2.0)]:
            self.assertEqual(audit(FIXTURE,indices,(0,2))["status"],"unknown")
            self.assertEqual(audit(FIXTURE,(0,2),indices)["status"],"unknown")
    def test_all_schema_permutations(self):
        self.assertEqual(stress(), {"permutations":24,"correct_mapping_passes":24,
            "legacy_paired_endpoint_matches":24,"legacy_paired_semantic_mismatches":22,
            "legacy_paired_semantically_correct":2})
    def test_export(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory)/"regression.py"
            subprocess.run([sys.executable,"firstdiff.py","--export-regression",str(p)],check=True,capture_output=True)
            incorrect=subprocess.run([sys.executable,str(p),"wrong"],capture_output=True,text=True)
            correct=subprocess.run([sys.executable,str(p),"fixed"],capture_output=True,text=True)
            self.assertNotEqual(incorrect.returncode,0)
            self.assertIn("[22, 5]",incorrect.stderr)
            coincidence=subprocess.run([sys.executable,str(p),"coincident"],capture_output=True,text=True)
            self.assertNotEqual(coincidence.returncode,0)
            self.assertIn("numeric match hides wrong named channels",coincidence.stderr)
            self.assertEqual(correct.returncode,0)
            self.assertIn("[22, 43]",correct.stdout)
