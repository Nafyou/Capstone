"""Run python -m unittest deadline_audit_test.py."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import subprocess
import unittest
import json
import sys
from deadline_audit import summarize

D=datetime(2026,7,27,tzinfo=timezone.utc)
def job(outcome="SUCCESS", start=-1,finish=0,due=0,kind="kit supply"):
    ts=lambda d:None if d is None else D+timedelta(seconds=d)
    return {"payload":json.dumps({"job_type":kind}),"outcome":outcome,
            "start_time":ts(start),"finish_time":ts(finish),"due_date":ts(due),"release_date":ts(-5)}

class AuditTests(unittest.TestCase):
    def test_ties_late_starts_and_median(self):
        s=summarize([job(start=0,finish=0),job(start=1,finish=10),job(start=0,finish=4),
                     job("FAILURE",start=1,finish=10),job(kind="charging")])
        self.assertEqual((s["kit_jobs"],s["success"],s["on_time_success"],s["late_success"]),(4,3,1,2))
        self.assertEqual(s["already_late_at_start"],2)
        self.assertEqual(s["late_success_already_late_at_start"],1)
        self.assertEqual(s["median_lateness_s_late_success"],7)
        self.assertEqual(s["confirmed_on_time_success_rate"],.25)
        self.assertEqual(s["on_time_success_release_to_start_median_s"],5)
        self.assertEqual(s["late_success_release_to_start_median_s"],5.5)
        self.assertEqual(s["late_success_start_to_finish_median_s"],6.5)
    def test_unknowns_denominators(self):
        s=summarize([job(None),job("NONE"),job(start=None,finish=None),job(due=None),job("FAILURE")])
        self.assertEqual(s["unknown_outcome"],2)
        self.assertEqual(s["success"],2)
        self.assertEqual(s["failure"],1)
        self.assertEqual(s["success_missing_due_or_finish"],2)
        self.assertEqual(s["missing_due"],1)
        self.assertEqual(s["missing_finish"],1)
        self.assertEqual(s["missing_start"],1)
        self.assertEqual(s["confirmed_success_rate"],.4)
        self.assertEqual(s["confirmed_on_time_success_rate"],0)
        self.assertIsNone(s["median_lateness_s_late_success"])
    def test_empty_scope(self):
        s=summarize([job(kind="charging"),dict(payload=None)])
        self.assertEqual(s["unknown_job_type"],1)
        self.assertIsNone(s["confirmed_success_rate"])
    def test_cli_real_parquet_and_duplicate_guard(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/"test_jobs.parquet"
            pq.write_table(pa.Table.from_pylist([job(),job(finish=3)]),f)
            script=Path(__file__).with_name("deadline_audit.py")
            out=subprocess.run([sys.executable,str(script),p],check=True,capture_output=True,text=True)
            self.assertEqual(json.loads(out.stdout)["total"]["late_success"],1)
            nested=Path(p)/"nested"
            nested.mkdir()
            pq.write_table(pa.Table.from_pylist([job()]),nested/f.name)
            out=subprocess.run([sys.executable,str(script),p],capture_output=True,text=True)
            self.assertNotEqual(out.returncode,0)

if __name__=="__main__":
    unittest.main()
