import json
from pathlib import Path
import subprocess
import sys
import unittest
from agent import advise
from benchmark import pose

BASE = dict(hint_ms=500, timing_error_ms=40, measurement_error=.01)


class Agent(unittest.TestCase):
    def cli(self, payload=None, code=0):
        args = [sys.executable, str(Path(__file__).with_name('agent.py'))]
        if payload is None:
            args.append('--schema')
        elif not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        p = subprocess.run(args, input=payload, capture_output=True, timeout=3)
        self.assertEqual(p.returncode, code, p.stderr)
        self.assertEqual(p.stderr, b'')
        self.assertEqual(len(p.stdout.splitlines()), 1)
        return json.loads(p.stdout)

    def test_help_and_schema_examples(self):
        p = subprocess.run([sys.executable, str(Path(__file__).with_name('agent.py')), '--help'],
                           capture_output=True, text=True, timeout=3)
        self.assertEqual(p.returncode, 0)
        self.assertEqual(p.stderr, '')
        self.assertIn('stdin', p.stdout)
        self.assertIn('--schema', p.stdout)
        self.assertIn('echo', p.stdout)
        schema = self.cli()
        self.assertIn('stdin', schema['transport']['request'])
        for example in schema['examples']:
            reply = self.cli(example['stdin'])
            self.assertEqual(reply['status'], example['expected_status'])
            if 'expected_model' in example:
                self.assertEqual(reply['model'], example['expected_model'])

    def test_discover_plan_measure(self):
        self.assertEqual(self.cli()['version'], 1)
        plan = self.cli(BASE)
        self.assertEqual(plan['status'], 'planned')
        for d, model in [(.74, 'straight'), (1.005, 'turn')]:
            result = self.cli(dict(BASE, observed_spacing=d, observed_at_ms=plan['probe_ms']))
            self.assertEqual(result['status'], 'resolved')
            self.assertEqual(result['model'], model)

    def test_abstentions(self):
        for kwargs, reason in [({'timing_error_ms': 100}, 'uncertainty_overlap'),
                               ({'observed_at_ms': 10, 'observed_spacing': 1}, 'ambiguous_measurement'),
                               ({'observed_spacing': .9}, 'outside_model')]:
            result = self.cli({**BASE, **kwargs})
            self.assertEqual(result['status'], 'abstain')
            self.assertEqual(result['reason'], reason)
            self.assertIsNone(result['model'])

    def test_fail_closed(self):
        for payload, error in [(b'not json', 'invalid_json'), (b'\xff', 'invalid_json'),
                               (b'{"a":1,"a":2}', 'duplicate_field'), (b' '*8193, 'too_large'),
                               ({}, 'missing_field'), ([], 'expected_object'), (dict(BASE, extra=1), 'unknown_field'),
                               (dict(BASE, hint_ms=True), 'invalid_number'), (dict(BASE, hint_ms=float('nan')), 'invalid_number'),
                               (dict(BASE, hint_ms=100), 'timing_bound'), (dict(BASE, measurement_error=-1), 'out_of_range'),
                               (dict(BASE, observed_at_ms=500), 'missing_observation')]:
            result = self.cli(payload, 2)
            self.assertEqual(result['status'], 'error')
            self.assertEqual(result['error_code'], error)
            self.assertIsNone(result['model'])

    def test_threshold(self):
        gap = 1 - advise(**BASE)['predictions']['straight'][1]
        self.assertEqual(advise(500, 40, gap/2)['status'], 'abstain')
        self.assertEqual(advise(500, 40, gap/2-.001)['status'], 'planned')

    def test_true_path_not_excluded_within_bounds(self):
        for timing in (0, 40, 100, 170):
            for offset in range(-timing, timing+1, 5):
                for tick in range(240, 761, 10):
                    for model in ('straight', 'turn'):
                        distance = abs(pose(model, tick, 500+offset))
                        for noise in (-.01, 0, .01):
                            result = advise(500, timing, .01, distance+noise, tick)
                            self.assertIn(model, result['possible_models'])


if __name__ == '__main__':
    unittest.main()
