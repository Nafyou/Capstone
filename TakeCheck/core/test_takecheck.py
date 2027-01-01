import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from takecheck import fixture, score, plan, report, load_dataset

HERE=Path(__file__).parent
class Tests(unittest.TestCase):
    def test_cli_fixture(self):
        r=json.loads(subprocess.check_output(["python3",str(HERE/"takecheck.py"),"--fixture","--budget","6"]))
        self.assertEqual(r,json.loads((HERE/"sample.json").read_text()))
        self.assertTrue(r["synthetic"])
        self.assertEqual(r["stats"]["controls"],1)
        self.assertEqual(len(r["queue"]),6)
        self.assertTrue(any(q["episode"]==4 for q in r["queue"]))
        for i,q in enumerate(r["queue"]):
            self.assertEqual(q["trace"][0]["frame"],q["start"])
            self.assertEqual(q["trace"][-1]["frame"],q["end"])
            self.assertTrue(all(x["episode"]!=q["episode"] or x["end"]<q["start"] or x["start"]>q["end"] for x in r["queue"][:i]))
    def test_float32_jitter_not_flagged(self):
        import struct
        rows=[dict(episode_index=0,frame_index=i,timestamp=struct.unpack("f",struct.pack("f",i/10))[0]) for i in range(500)]
        self.assertTrue(all(p["score"]==0 for p in score(rows,10)))
        rows[250]["timestamp"]+=0.025
        self.assertGreater(score(rows,10)[250]["score"],6)

    def test_no_budget_and_no_flags(self):
        rows,fps=fixture()
        self.assertEqual(plan(score(rows,fps),0,fps),[])
        self.assertEqual(plan(score(rows,fps),1,fps)[0]["kind"],"flag")
        self.assertEqual(plan([dict(frame=1,episode=0,score=0,reason="none")],1,30)[0]["kind"],"control")
        q=plan([dict(frame=i,episode=0,score=0,reason="none") for i in range(10)],3,30)
        self.assertEqual([x["kind"] for x in q],["control"])
    def test_duplicates(self):
        rows,fps=fixture()
        with self.assertRaises(ValueError): score(rows+[rows[0]],fps)
    def test_no_boundary_jump(self):
        rows,fps=fixture()
        self.assertTrue(all(p["signals"]["action_jump"] is None for p in score(rows,fps) if p["frame"]==0))
    def test_local_parquet_cli(self):
        import pyarrow as pa
        import pyarrow.parquet as pq
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"meta").mkdir()
            (root/"data/chunk-000").mkdir(parents=True)
            (root/"meta/info.json").write_text('{"fps":30,"codebase_version":"v3.0"}')
            rows,fps=fixture()
            pq.write_table(pa.Table.from_pylist(rows),root/"data/chunk-000/file-000.parquet")
            r=json.loads(subprocess.check_output(["python3",str(HERE/"takecheck.py"),"--dataset",str(root)]))
            protected=root/"meta/info.json"
            original=protected.read_bytes()
            denied=subprocess.run(["python3",str(HERE/"takecheck.py"),"--dataset",str(root),"--output",str(protected)],capture_output=True)
            self.assertNotEqual(denied.returncode,0)
            self.assertEqual(protected.read_bytes(),original)
            self.assertFalse(r["synthetic"]) # source is a parquet, ground truth still synthetic!
            self.assertEqual(r["queue"],report(rows,fps,6,"fixture",True)["queue"])
