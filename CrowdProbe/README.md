# CrowdProbe

**Which 24 pedestrian crossings would you test if you had 192 to choose from?**

A small, deterministic stress test for social navigation. A delivery robot moves past two pedestrians. Sometimes it sees them too late to brake. Four ways of picking experiments compete to find those failures using the same number of simulator calls.

**The surprising part:** learning from previous near misses helps, but here a pencil-and-paper estimate of braking distance helps much more.

![Mean contact cases discovered per 24 tests: braking rule 22.72, adaptive 6.41, uniform 4.44, fixed 4.03](comparison.svg)

## Try it

Download [replay.html](replay.html) and open it locally. No server, network or dependencies. Switch visibility from **0.35 m** to **1 m** to **2.6 m**. At the second crossing an overlap becomes a 1.7 cm gap, then a comfortable pass. The player uses three handpicked interventions, not the benchmark sample.

To reproduce the study with Python 3.10+ (tested on 3.12):

```sh
python3 -m unittest -v
python3 crowdprobe.py --output my_run.json
python3 replay.py
```

The last command regenerates the offline player. Try changing the test budget with `python3 crowdprobe.py --budget 12 --seeds 64`. For an entirely new set of cases use new seed indices in `pool`; increasing the seed count retains the original prefix.

## What happened?

32 matched trials. Each gets a fresh pool of 192 independent synthetic scenes, and each selector gets **24 distinct evaluations** in that same pool. That's 3,072 evaluations, not necessarily distinct scenes across selectors. These are *search yields*, not estimates of real-world collision probabilities.

| Selection policy | Mean contact cases / 24 ↑ | Mean first contact index ↓ | Pools with contact |
|:--|--:|--:|--:|
| Physics rule | 22.72 | 1.00 | 32/32 |
| Adaptive | 6.41 | 7.13 | 32/32 |
| Uniform random | 4.44 | 5.94 | 32/32 |
| Fixed space-filling | 4.03 | 8.06 | 31/32 |

First contact uses one-based indexing, with 25 recorded for a miss. Adaptive beat uniform in 27 trials, tied twice and lost three times. Its mean paired difference was +1.97 cases (sample SD 2.32 across pools). Uniform still found the first failure faster on average. The physics rule won against adaptive in all 32 pools. We added that rule after seeing the first three results: this is exploratory, not a held-out comparison.

**Why the gap?** The physics rule knows exactly which variables ought to matter in this world. The generic selector only sees distances between normalized scenarios and past clearances. Also, counting contact cases rewards finding many similar failures. It does not measure the number of distinct bugs.

## The selectors

All selectors see the five input parameters, never an unqueried outcome. Each call to `evaluate(index)` costs one unit. There is no full-pool label prepass. Selection compute is not budgeted.

- **Uniform:** sample without replacement with a separate random stream.
- **Fixed:** choose the point closest to the center of the unit cube, then maximize distance to the nearest selected point. No outcome feedback.
- **Adaptive:** same first seven points as fixed. After that, reserve every third call for space filling (zero-based step divisible by three). Otherwise minimize `abs(nearest observation's signed gap) / 0.2 m + distance to that observation`. This favors both sides of the contact boundary, not necessarily the deepest failures.
- **Physics:** rank by descending `cruise_speed² / (2 × braking) + combined_radius − visibility − pedestrian_speed × min(abs(phase_a), abs(phase_b))`. All terms are metres. This rough hazard score assumes cruising between crossings; it ignores the delay caused by yielding to the first person. It uses no simulated outcomes.

## What exactly is simulated?

The robot is a radius 0.32 m disc traveling from x = 0 to x = 9 m at up to 1.2 m/s. Two radius 0.28 m discs walk in opposite vertical directions at x = 3 and 6 m. Both keep walking regardless of the robot. Independent uniform inputs:

| Parameter | Range |
|:--|:--|
| Arrival offset A, B (separate draws relative to robot cruising) | −2 to +2 s |
| Distance before each crossing at which the walker becomes visible | 0.35–2.75 m |
| Shared pedestrian speed | 0.7–1.8 m/s |
| Robot braking magnitude | 0.65–2.45 m/s² |

Every 0.1 s, the robot predicts the minimum gap to visible walkers over 1.6 s **assuming immediate cruise**. Below 0.2 m, it brakes; otherwise it accelerates at 1 m/s² up to cruise. Each step uses the updated velocity. For actual separation, project the relative position onto the relative motion segment and clamp to the step interval. This detects between-frame contacts. Gap ≤ 0 counts once per scene. Discs pass through one another after contact; there is no impact model.

[results.json](results.json) stores aggregate means, paired differences, per-seed metrics and ordered zero-based scene indices. `trials[i]` corresponds to seed i. `crossings_hit` counts distinct closest-crossing labels among contact cases. `buffered_stops` counts cases with a full stop where cruising would have avoided physical contact, **not** necessarily preserved the comfort buffer. A stop like this is not automatically a mistake. Delay is excess over 7.5 s, measured at the first goal-reaching tick, capped by the 20 s episode limit. A timeout is counted separately.

Reconstruct the first adaptive query of trial 0:

```python
import json
from pathlib import Path
from crowdprobe import Scene, pool, simulate

study = json.loads(Path("results.json").read_text())
index = study["trials"][0]["adaptive"]["query_order"][0]
scene = Scene.from_unit(pool(0, study["pool_size"])[index])
trace = []
print(scene, simulate(scene, trace))
print(trace[:3])  # [seconds, robot x, pedestrian A y, pedestrian B y, robot speed]
```

## Where this fits

[HuNavSim](https://github.com/robotics-upo/hunav_sim) provides ROS 2 human behavior models, configurable behavior trees and evaluation tools. CrowdProbe asks a narrower question upstream: **which experiments deserve a simulator run?** This is independent code, not a fork, ROS adapter, replacement or head-to-head comparison.

A useful next test: freeze these selectors, then change the controller and add pedestrians who react to the robot. Feed observed clearance back through the `evaluate` callback. Measure whether the physics advantage survives and whether multiple hits collapse into one failure mechanism. No physical robot, human study or safety validation is implied.

## New-seed replication: did the result generalize?

We froze all four selectors and the simulator, then repeated the same
experiment on 32 fresh pool seeds (1000–1031), without changing any weights,
budgets or scenario ranges. This is a new-seed replication, **not** a test on
different dynamics, controllers, pedestrian behavior or hardware. The seed
range was chosen before this replication run; it is not a preregistered study.

```sh
python3 replicate.py --output replication.json
python3 -m unittest -v
```

| Policy | Discovery seeds: mean hits / 24 | New seeds: mean hits / 24 | New seeds: mean first-hit index |
|:--|--:|--:|--:|
| Physics | 22.72 | 23.03 | 1.00 |
| Adaptive | 6.41 | 6.16 | 5.94 |
| Uniform | 4.44 | 5.66 | 5.75 |
| Fixed | 4.03 | 4.47 | 6.31 |

The adaptive-vs-uniform paired advantage fell from **1.97** extra cases to
just **0.50** cases (paired SD 3.19; 16 wins, 2 ties, 14 losses). Thus
we would not claim robust superiority over random search. The physics rule
beat adaptive in every new trial as well as every original trial.
Its advantage is still specific to this deliberately simple,
kinematic crossing model and case-counting objective: many contact cases
can represent one bug. New-seed performance does not establish real-world
safety or superiority to other social navigation simulators.

The discovery and replication results remain separate. See
[replication.json](replication.json) for all paired observations and ordered
queries, including a SHA-256 digest of the exact simulator source used.
Another 3,072 charged evaluations were run, for 6,144 across both studies.
