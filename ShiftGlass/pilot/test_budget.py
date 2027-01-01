import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLE = (HERE / 'example.csv').read_bytes()


class Budget(unittest.TestCase):
    def cli(self, data=SAMPLE, advance=2, cut=25):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'trace.csv'
            path.write_bytes(data)
            return subprocess.run([sys.executable, HERE / 'budget.py', path,
                                   '--advance-s', str(advance), '--cut-pct', str(cut)],
                                  capture_output=True)

    def test_partitions(self):
        result = self.cli()
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data['observed'], dict(on_time=1, late=5, failed=1, late_started_after_due=1))
        self.assertEqual(data['independent_ceiling_counts'], dict(instant_execution=4, immediate_start=2, both=5))
        self.assertEqual(sorted(data['scenario']['exclusive_late_counts'].values()), [1]*5)
        self.assertEqual(data['scenario']['combined'], 4)

    def test_extremes(self):
        for advance, cut, count in [(0,0,0),(0,100,4),(9,0,2),(9,100,5)]:
            result = self.cli(advance=advance, cut=cut)
            self.assertEqual(json.loads(result.stdout)['scenario']['combined'], count)

    def test_pre_release_deadline_and_exact_cut(self):
        data = SAMPLE.splitlines()[0] + b'\nhidden,SUCCESS,1,2,0,3\nprivate,SUCCESS,0,0,3,5\n'
        result = self.cli(data, cut=25)
        self.assertNotIn(b'hidden', result.stdout)
        self.assertEqual(json.loads(result.stdout)['scenario']['combined'], 0)
        self.assertEqual(json.loads(self.cli(data,cut=100).stdout)['scenario']['combined'], 1)

    def test_rejections(self):
        for bad in [b'', SAMPLE.splitlines()[0], SAMPLE+SAMPLE.splitlines()[1],
                    SAMPLE.replace(b'SUCCESS', b'private'), SAMPLE+b'private,SUCCESS,1,0,0,1',
                    SAMPLE+b'private,SUCCESS,0,1,0,0', SAMPLE+b'private,SUCCESS,0,0,NaN,1',
                    SAMPLE+b'private,SUCCESS,0,0,0,1,extra', SAMPLE+b'\xff']:
            result = self.cli(bad)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')
            self.assertNotIn(b'private', result.stderr)
        for a, c in [(-1,0),(0,101)]:
            self.assertNotEqual(self.cli(advance=a, cut=c).returncode, 0)


if __name__ == '__main__':
    unittest.main()
