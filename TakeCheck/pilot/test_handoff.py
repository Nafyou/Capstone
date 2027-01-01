import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / "core"
if not CORE.exists():
    CORE = HERE.parent / "takecheck" / "core"


class TestPacket(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "packet.json"
        self.queue = self.root / "queue.json"
        subprocess.run([sys.executable, "-B", CORE / "takecheck.py", "--fixture",
                        "--budget", "6", "--output", self.queue], check=True, capture_output=True)
        self.a, self.b = [HERE / f"review-{i}.json" for i in "ab"]

    def run_cli(self, code, *files):
        result = subprocess.run([sys.executable, "-B", HERE / "handoff.py", self.queue,
                                 *files, "-o", self.out], capture_output=True)
        self.assertEqual(code, result.returncode, result.stderr)
        if code != 2:
            return json.loads(self.out.read_text())

    def change(self, **changes):
        data = json.loads(self.a.read_text())
        path = self.root / "changed.json"
        path.write_text(json.dumps({**data, **changes}))
        return path

    def test_two_exports(self):
        p = self.run_cli(1, self.a, self.b)
        self.assertEqual([w["status"] for w in p["windows"]],
                         ["repeated", "conflict", "review", "keep", "keep", "missing"])
        self.assertEqual(sum(len(w["votes"]) for w in p["windows"]), 7)
        self.assertEqual(p["summary"]["needs_attention"], 4)
        self.assertNotIn("trace", self.out.read_text())
        before = self.out.read_bytes()
        self.run_cli(2, self.b)
        self.assertEqual(before, self.out.read_bytes())

    def test_wrong_dataset(self):
        p = self.run_cli(1, self.change(synthetic=False))
        self.assertEqual(p["summary"]["counts"], {"missing": 6})
        self.assertEqual(len(p["stale"]), 4)

    def test_shifted_boundary(self):
        votes = json.loads(self.a.read_text())["decisions"]
        votes[0]["end"] += 1
        p = self.run_cli(1, self.change(decisions=votes))
        self.assertEqual(len(p["stale"]), 1)
        self.assertTrue(p["issues"])

    def test_invalid_choice(self):
        votes = json.loads(self.a.read_text())["decisions"]
        votes[0]["decision"] = "delete"
        self.run_cli(2, self.change(decisions=votes))
        self.assertFalse(self.out.exists())

    def test_human_signoff(self):
        votes = [dict(episode=str(q["episode"]), start=q["start"], frame=q["frame"],
                      end=q["end"], decision="keep", elapsed_ms=500)
                 for q in json.loads(self.queue.read_text())["queue"]]
        p = self.run_cli(0, self.change(decisions=votes, unreviewed=0))
        self.assertEqual(p["next"], "human sign-off")
