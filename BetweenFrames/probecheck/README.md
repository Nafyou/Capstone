# Between Frames · If you could take one more photo

A start and finish can hide 480 overlapping pairs. One extra observation can distinguish the two paths in this example, **if you know roughly when the robots move.** A clever optimizer did no better than trusting the scheduled midpoint. An inaccurate schedule made both worse than a fixed camera.

Run from this directory with Python 3.10+ (standard library only):

```sh
python -m unittest -v
python benchmark.py
```

This regenerates [results.csv](results.csv). No network, training, random seeds or downloads. Tested on Python 3.12.

## Why the pictures agree

Place 256 discs on a 16 × 16 square grid, one pitch apart, diameter 0.8 pitch. The goal is a quarter turn around the grid center. We prescribe trajectories, not contact physics. An overlap means two plans conflict, not that two real robots could pass through each other.

At progress u, multiply each starting position, written as a complex number, by:

- **Straight:** (1 − u) + iu. Neighbor distance is √((1 − u)² + u²). It drops below 0.8 between approximately 23.54% and 76.46% of the maneuver. All 2 × 16 × 15 = 480 edge neighbors touch or overlap there. The shortest diagonal stays at least one pitch.
- **Turn together:** exp(iπu/2). Neighbor distance stays at one pitch.

Both multipliers start at 1 and finish at i. Even with IDs, the two endpoint snapshots are indistinguishable.

## One probe, four policies

For this extension the move occupies **200 ms** of a 1,000 ms gap, with stationary tails. Its predicted center is available as command metadata, independent of the hidden path. We cross 11 hints (300 through 700 ms in 40 ms steps) with every timing error in each family and both paths. Each policy is evaluated on the same worlds.

1. **Midpoint:** observe at 500 ms.
2. **Uniform:** choose one interior 10 ms grid tick uniformly. We average all 99 separate one-probe alternatives, never pooling observations.
3. **Hint:** observe at the predicted center.
4. **Maximin:** choose the tick with the largest worst-case difference between predicted neighbor distances, assuming errors of −40, −20, 0, +20 or +40 ms. The only input is the hint. This fixed prior is not retuned for the stress tests.

At the chosen instant observe the relative displacement of one labeled neighboring pair divided by its initial displacement. With noiseless measurements the straight trajectory lies on x + y = 1 and the rotating one on x² + y² = 1 in the first quadrant. Identify a model only if exactly one matches. Otherwise abstain. **Resolving the model is different from seeing contact.** The CSV reports both; direct contact uses only straight-path trials as its denominator.

| Timing error (ms) | Worlds | Midpoint resolved | Uniform expected | Hint | Maximin |
|---|---:|---:|---:|---:|---:|
| −40 to 40, step 20 | 110 | 41.82% | 19.19% | 100% | 100% |
| −180 to 180, step 20 | 418 | 38.76% | 19.19% | 47.37% | 47.37% |
| ±140, ±160, ±180 | 132 | 33.33% | 19.19% | 0% | 0% |

All unresolved cases were abstentions. The first and last rows are subsets of the middle row; do not sum them. In this symmetric family separation rises toward the center, so the maximin solution is exactly the hint. With a 160 ms timing error that camera sees stationary robots. The result credits metadata, not the optimizer.

## Where this breaks

These are exact grid counts for two known synthetic models, not field error rates. A third path could agree at all three observation times yet collide in an unobserved interval. Measurement noise, time skew, deformations, acceleration bounds and tracking failures are not modeled. Distinguishing the models here does **not** certify safety. A real test would need independently timestamped motion and high-rate ground truth, and a held-out set that includes paths outside this model family.

## Agent tool · one call to plan, another to interpret

```sh
python agent.py --help
python agent.py --schema
echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01}' | python agent.py
echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01,"observed_at_ms":500,"observed_spacing":0.74}' | python agent.py
```

Local, read-only, no network or robot commands. Send one UTF-8 JSON object then close stdin (8 KiB maximum). Read one JSON object from stdout. Exit 0 covers valid decisions **including abstentions**. Exit 2 contains an input error with a stable error_code. The versioned schema lists transport, executable commands, runnable JSON examples, fields, units, ranges and reason codes. Use --help for a human-readable quick start.

- **planned**: take a snapshot at probe_ms. The two predicted intervals stay separate even with the specified measurement error.
- **resolved**: model names the sole candidate consistent with the measurement and assumptions. This does not certify safety.
- **abstain**: no guaranteed separation before sampling, more than one candidate fits, or neither fits. Retain the original log and flag for review. Do not guess.
- **error**: fix the request before proceeding.

The CLI is a bounded-error extension, not the noiseless classifier used in the CSV. It needs only the distance between two originally adjacent labeled robots, divided by their starting separation. Use a hard bound on absolute spacing error, not a standard deviation. Supply the actual timestamp if the observation was not taken at probe_ms. Time is relative to the start of the one-second gap. No state is stored between calls, so repeat the same assumptions.

For offset x milliseconds from the actual maneuver center, chord spacing is √(0.5 + 2(min(|x|,100)/200)²); arc spacing is one. The largest possible |x| is smallest at the hint, making it the maximin choice without grid search. With the example bounds the predicted true spacings are [0.7071, 0.7616] versus [1, 1]. A reading of 0.74 ± 0.01 supports straight; 0.90 ± 0.01 fits neither. A timing error of ±100 ms allows both models to look stationary. **Incorrect bounds can cause a confident wrong answer**: a 160 ms late straight maneuver can look like a turn if the caller declares only ±40 ms. Untrusted timing should trigger abstention upstream.

Python caller:

```python
import json, subprocess, sys

def ask(payload):
    p = subprocess.run([sys.executable, "agent.py"], input=json.dumps(payload),
                       text=True, capture_output=True, timeout=3)
    if p.returncode not in (0, 2):
        raise RuntimeError("probe process failed")
    return json.loads(p.stdout)

settings = dict(hint_ms=500, timing_error_ms=40, measurement_error=.01)
plan = ask(settings)
if plan["status"] == "planned":
    # Example fixture. In use, replace with a measured distance and actual time.
    decision = ask(dict(settings, observed_spacing=.74, observed_at_ms=plan["probe_ms"]))
    print(decision["model"] if decision["status"] == "resolved" else decision["reason"])
else:
    print(plan["error_code"] or plan["reason"])
```
