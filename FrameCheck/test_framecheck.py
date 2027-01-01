import io
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest

from framecheck import evaluate, load, sweep, HEADER

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "examples/crossing.csv"


class Geometry(unittest.TestCase):
    def test_stationary(self):
        self.assertEqual(sweep((0, 1), (0, 1), 1, 0), (0, 0, (0, 1)))
        self.assertIsNone(sweep((0, 2), (0, 2), 1, 0)[2])

    def test_tangent_and_margin(self):
        self.assertEqual(sweep((-1, 2), (1, 2), 1, 1), (1, .5, (.5, .5)))
        self.assertIsNone(sweep((-1, 2), (1, 2), 1, .99)[2])

    def test_endpoints(self):
        self.assertEqual(sweep((1, 0), (2, 0), 1, 0)[2], (0, 0))
        self.assertEqual(sweep((2, 0), (1, 0), 1, 0)[2], (1, 1))

    def test_dense_reference(self):
        rng = random.Random(38)
        for _ in range(100):
            p, q = complex(rng.uniform(-3, 3), rng.uniform(-3, 3)), complex(rng.uniform(-3, 3), rng.uniform(-3, 3))
            gap, u, window = sweep((p.real, p.imag), (q.real, q.imag), 1, 0)
            dense = min(abs(p + (q-p)*i/1000) - 1 for i in range(1001))
            self.assertLessEqual(gap, dense + 1e-12)
            self.assertLessEqual(dense - gap, abs(q-p)/2000 + 1e-12)
            if window:
                self.assertLessEqual(window[0], u)
                self.assertLessEqual(u, window[1])
                for x in window:
                    if 0 < x < 1:
                        self.assertAlmostEqual(abs(p + (q-p)*x), 1)

    def test_merge_then_separate(self):
        frames = [(i, {"a": (x, 0), "b": (0, 0)}) for i, x in enumerate([2, 0, 0, 2, -2])]
        r = evaluate(frames, {"a": .5, "b": .5})
        self.assertEqual((r["total"], r["hidden"]), (2, 1))
        self.assertEqual(r["pairs"][0]["episodes"][0]["end_s"], 2.5)

    def test_bad_logs(self):
        prefix = ",".join(HEADER) + "\n0,a,0,0,1\n0,b,0,0,1\n1,a,0,0,1\n"
        for tail in ("", "1,a,1,1,1", "1,b,nan,1,1", "1,b,1,1,2", "1,b,1,1,0",
                     "1,b,2,2", "0,b,0,0,1", "1,<evil>,1,1,1"):
            with self.assertRaises(ValueError):
                load(io.StringIO(prefix + tail))

    def test_cli_and_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "replay.html"
            cmd = [sys.executable, str(ROOT / "framecheck.py"), str(SOURCE)]
            run = subprocess.run(cmd + ["--html", str(dest), "--fail-on", "hidden"],
                                 cwd=tmp, capture_output=True)
            self.assertEqual(run.returncode, 1)
            r = json.loads(run.stdout)
            self.assertEqual((r["total"], r["hidden"]), (2, 1))
            self.assertAlmostEqual(r["pairs"][0]["closest_s"], 1)
            self.assertAlmostEqual(r["pairs"][0]["gap_m"], -.5)
            self.assertEqual(dest.read_bytes(), (ROOT / "index.html").read_bytes())
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(cmd + ["--html", str(dest)], capture_output=True).returncode, 2)


if __name__ == "__main__":
    unittest.main()
