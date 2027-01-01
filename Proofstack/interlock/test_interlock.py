import unittest
import json
import subprocess
import sys
from pathlib import Path
from interlock import run, orders, POLICIES


class Check(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(len(set(orders())), 30)  # 5! / 4
        self.assertIn("VRABD", set(orders()))
        self.assertIn("RDABV", set(orders()))

    def test_near_miss_and_control(self):
        self.assertEqual(run("RVABD", "at_fanout")["leaked"], ["A"])
        self.assertFalse(run("VRABD", "at_fanout")["leaked"])
        self.assertFalse(run("RAVBD", "at_fanout")["leaked"])
        self.assertEqual(run("RVABD", "cancel_group")["missed"], ["B"])

    def test_exhaustive(self):
        for o in orders():
            for policy in POLICIES:
                r = run(o, policy)
                self.assertTrue(r["confirmed"])
                self.assertIn("D | Duplicate receipt ignored.", r["trace"])
                if policy == "interlock":
                    self.assertEqual((r["leaked"], r["missed"]), ([], []))

    def test_cli(self):
        path = Path(__file__).with_name("interlock.py")
        data = json.loads(subprocess.check_output([sys.executable, path, "--json"]))
        self.assertEqual([data[p]["leaks"] for p in POLICIES], [18, 12, 0, 0])
        self.assertEqual(data["cancel_group"]["missed"], 18)
        self.assertEqual(data["interlock"]["failures"], [])
