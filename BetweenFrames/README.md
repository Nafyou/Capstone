# Between Frames

**256 robots. Identical position logs. One path has 480 overlapping pairs; the other has none.**

![A visualization of the same robot swarm taking straight and circular paths](demo.gif)

A position log tells you where a robot was, not where it went. This interactive experiment makes the missing second visible, then lets you change the motion without changing a single recorded endpoint.

## Try it

Download or clone this directory, then open `web/dist/index.html` locally in your browser. Everything runs on the device.

1. Pause and scrub toward **500 ms**. The straight-path swarm contracts; the rigid-turn swarm keeps its spacing.
2. Switch the log from **1 Hz** to **2 Hz**. The extra sample reveals what the first log missed.
3. Press **31%** then **32%**. The controls jump to the midpoint: one percentage point of bend eliminates all 480 overlaps. At either setting, the 1 Hz log is identical.
4. Try **One extra frame**. Choose a timestamp before revealing a 200 ms maneuver. Play again with an unreliable timing hint. Identifying the path and actually seeing an overlap are different goals.

| Bend | Minimum center spacing | Pairs overlapping at midpoint |
|:--|--:|--:|
| 0% | 0.707107 | 480 |
| 31% | 0.797904 | 480 |
| 32% | 0.800833 | 0 |
| 100% | 1.000000 | 0 |

Disc diameter = 0.8 pitch. The exact threshold is approximately 31.7157%; at that threshold the discs are tangent.

## The technical idea

Represent a starting position by the complex number p. The straight and circular paths both start at p and finish at ip. Blend them using a parameter b between zero and one:

```text
position(p,t) = p · [(1−b)(1−t+it) + b exp(iπt/2)]
min spacing  = (1−b)/√2 + b
```

Rather than search over 32,640 unordered pairs at every frame, use the fact that the entire grid undergoes a scaled rotation. Only the 480 horizontal and vertical neighboring pairs can overlap. The correction changes the hidden trajectory while preserving the sampled endpoints, an application of the calibrated-correction idea in [Heuristica](https://nafyou.github.io/heuristica/#loop).

[Read the whole-interval proof](proof/PROOF.md) and run the independent pairwise verifier.

## If you could take one more photo

In a separate experiment, the maneuver occupies just 200 ms of an otherwise stationary one-second gap. Can an agent select a useful observation time? We compared a fixed midpoint, uniform sampling, a timing hint and a maximin policy on the same synthetic worlds.

| Timing errors | Fixed midpoint | Timing hint | Maximin |
|:--|--:|--:|--:|
| ±40 ms or less | 41.82% | 100% | 100% |
| ±180 ms or less | 38.76% | 47.37% | 47.37% |
| 140–180 ms in either direction | 33.33% | 0% | 0% |

These percentages measure noiseless model identification, not detection accuracy or safety. Under this symmetric model the maximin optimizer is exactly equivalent to the hint. More elaborate optimization did not help.

The [agent tool](probecheck/README.md) plans one probe under bounded timing and measurement error, then interprets its result. It abstains when the observations cannot distinguish the models.

## Reproduce

```sh
# Browser build and control tests (Node 24+)
cd web
node build.mjs
node test.mjs
node challenge-test.mjs
cd ..

# Independent mathematical verifier (Python 3 + NumPy)
python proof/verify.py

# Synthetic probe benchmark & tests (Python 3.10+, standard library)
cd probecheck
python -m unittest -v
python benchmark.py

# Ask the agent to plan a probe
echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01}' | python agent.py

# Interpret the observation as a separate call
echo '{"hint_ms":500,"timing_error_ms":40,"measurement_error":0.01,"observed_at_ms":500,"observed_spacing":0.74}' | python agent.py
cd ..
```

The web tests step through 101,101 bend/time combinations and exercise controls in a mock DOM. The proof supplies the continuous-time argument that grid testing alone cannot establish. For exact fixture design and per-policy counts see [the benchmark](probecheck/results.csv); for video reproduction see [the film instructions](film/README.md).

## Scope

These are prescribed 2D disc trajectories, not contact physics or physical-robot experiments. There is no claim of new robotics safety certification, equal speed/torque feasibility, or guaranteed collision avoidance from sparse logs. The agent operates only on two stated synthetic models and assumes valid timing and noise bounds; incorrect bounds can lead to confident wrong answers.
