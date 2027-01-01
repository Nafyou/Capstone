"""Between Frames: one-shot, bounded-error probe for two candidate motions."""
import json
import math
import sys

LIMIT = 8192
HELP = """Usage: python agent.py [--help | --schema]

With no arguments, send one UTF-8 JSON request on stdin (then EOF).
Reads at most 8192 bytes; writes exactly one JSON object to stdout.
No network, no robot commands. No safety certification.

Plan:
  echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01}' | python agent.py

Interpret a measurement:
  echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01,"observed_at_ms":500,"observed_spacing":0.74}' | python agent.py

--schema  Machine-readable contract, examples, and status/reason codes.
--help    This page.
Exit 0: valid result, including abstention. Exit 2: invalid request.
"""

SCHEMA = {
    "version": 1,
    "transport": {
        "command": ["python", "agent.py"],
        "request": "UTF-8 JSON object on stdin, terminated by EOF; no positional arguments.",
        "response": "One newline-terminated UTF-8 JSON object on stdout.",
        "schema_command": ["python", "agent.py", "--schema"],
        "help_command": ["python", "agent.py", "--help"],
    },
    "examples": [
        {"description": "Plan a probe",
         "stdin": {"hint_ms": 500, "timing_error_ms": 40, "measurement_error": .01},
         "expected_status": "planned"},
        {"description": "Interpret a measurement",
         "stdin": {"hint_ms": 500, "timing_error_ms": 40, "measurement_error": .01,
                   "observed_at_ms": 500, "observed_spacing": .74},
         "expected_status": "resolved", "expected_model": "straight"},
        {"description": "Recognize insufficient evidence",
         "stdin": {"hint_ms": 500, "timing_error_ms": 100, "measurement_error": .01},
         "expected_status": "abstain"},
    ],
    "task": "Choose one probe, or interpret the spacing of two originally adjacent labeled discs.",
    "assumptions": [
        "One 200 ms quarter turn of a rigid grid or straight chord interpolation; stationary outside move.",
        "The entire move is inside [0,1000] ms. Uncertainties are hard symmetric bounds.",
        "Spacing is measured in initial neighbor pitches. No inference about safety or unmodeled paths.",
    ],
    "input": {
        "type": "object", "additionalProperties": False,
        "required": ["hint_ms", "timing_error_ms", "measurement_error"],
        "properties": {
            "hint_ms": {"type": "number", "minimum": 100, "maximum": 900,
                        "description": "Predicted center of the move, relative to start of log gap."},
            "timing_error_ms": {"type": "number", "minimum": 0, "maximum": 400,
                                "description": "Bound on center error. hint_ms ± timing_error_ms must be inside [100,900]."},
            "measurement_error": {"type": "number", "minimum": 0, "maximum": 10,
                                  "description": "Absolute spacing uncertainty in pitches."},
            "observed_spacing": {"type": "number", "minimum": 0, "maximum": 10,
                                 "description": "Optional measured neighbor spacing at probe_ms, in pitches."},
            "observed_at_ms": {"type": "number", "minimum": 0, "maximum": 1000,
                               "description": "Actual observation time if different from probe_ms. Requires observed_spacing."},
        },
    },
    "output": {
        "status": ["planned", "resolved", "abstain", "error"],
        "reason": ["intervals_separate", "uncertainty_overlap", "one_model_matches",
                   "ambiguous_measurement", "outside_model", "invalid_request"],
        "model": ["straight", "turn", None],
        "probe_ms": "Recommended time; sample one labeled neighbor pair then call again with observed_spacing.",
        "evaluated_ms": "Time of predictions, defaults to probe_ms.",
        "predictions": "Object keyed by straight and turn. [min,max] true spacing under timing uncertainty.",
        "possible_models": "Candidates consistent with the reading; both before a measurement.",
        "error_code": [None, "too_large", "invalid_json", "duplicate_field", "expected_object",
                       "unknown_field", "missing_field", "invalid_number", "out_of_range",
                       "timing_bound", "missing_observation", "usage"],
        "field": "Known field name for a validation error, else null.",
    },
    "max_input_bytes": LIMIT, "exit_codes": {"0": "valid request, including abstention", "2": "error"},
}


class Invalid(Exception):
    def __init__(self, code, field=None):
        self.code, self.field = code, field


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise Invalid('duplicate_field')
        obj[key] = value
    return obj


def parse(raw):
    if len(raw) > LIMIT:
        raise Invalid('too_large')
    try:
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique)
    except (ValueError, RecursionError):
        raise Invalid('invalid_json')
    if not isinstance(data, dict):
        raise Invalid('expected_object')
    spec = SCHEMA['input']
    if data.keys() - spec['properties'].keys():
        raise Invalid('unknown_field')
    for k in spec['required']:
        if k not in data:
            raise Invalid('missing_field', k)
    for k, val in data.items():
        bounds = spec['properties'][k]
        if type(val) not in (int, float) or (isinstance(val, float) and not math.isfinite(val)):
            raise Invalid('invalid_number', k)
        if not bounds['minimum'] <= val <= bounds['maximum']:
            raise Invalid('out_of_range', k)
    h, e = data['hint_ms'], data['timing_error_ms']
    if h-e < 100 or h+e > 900:
        raise Invalid('timing_bound', 'timing_error_ms')
    if 'observed_at_ms' in data and 'observed_spacing' not in data:
        raise Invalid('missing_observation', 'observed_spacing')
    return data


def spacing(offset):
    # Squared chord spacing is 1/2 + 2*(u-1/2)^2 during the move.
    return math.sqrt(.5 + 2*(min(100, offset)/200)**2)


def advise(hint_ms, timing_error_ms, measurement_error, observed_spacing=None, observed_at_ms=None):
    t = hint_ms if observed_at_ms is None else observed_at_ms
    dt = abs(t - hint_ms)
    bounds = {'straight': [spacing(max(0, dt-timing_error_ms)), spacing(dt+timing_error_ms)],
              'turn': [1., 1.]}
    # Conservative tolerance: do not decide when the intervals merely touch.
    err = measurement_error + 1e-12
    model, allowed = None, list(bounds)
    if observed_spacing is None:
        if bounds['straight'][1] + 2*err < 1:
            status, reason = 'planned', 'intervals_separate'
        else:
            status, reason = 'abstain', 'uncertainty_overlap'
    else:
        allowed = [k for k, (lo, hi) in bounds.items() if lo-err <= observed_spacing <= hi+err]
        if len(allowed) == 1:
            model = allowed[0]
            status, reason = 'resolved', 'one_model_matches'
        else:
            status = 'abstain'
            reason = 'ambiguous_measurement' if allowed else 'outside_model'
    return dict(version=1, status=status, reason=reason, model=model, probe_ms=hint_ms,
                evaluated_ms=t, predictions=bounds, possible_models=allowed, error_code=None, field=None)


def main():
    try:
        if sys.argv[1:] in (['--help'], ['-h']):
            print(HELP, end='')
            return 0
        if sys.argv[1:] == ['--schema']:
            result = SCHEMA
        elif len(sys.argv) != 1:
            raise Invalid('usage')
        else:
            result = advise(**parse(sys.stdin.buffer.read(LIMIT+1)))
        code = 0
    except Invalid as e:
        result = dict(version=1, status='error', reason='invalid_request', model=None,
                      probe_ms=None, evaluated_ms=None, predictions=None, possible_models=[],
                      error_code=e.code, field=e.field)
        code = 2
    print(json.dumps(result, allow_nan=False, separators=(',', ':')))
    return code


if __name__ == '__main__':
    sys.exit(main())
