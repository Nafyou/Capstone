# FrameCheck

**Two recorded positions look clear. What happened in between?**

FrameCheck compares frame-by-frame clearance with the exact closest approach of linearly moving discs. Use it to audit a social-navigation replay before blaming a planner or claiming a clean run. No ROS install, browser server, or Python packages required.

Open **index.html** locally to scrub through the included synthetic crossing. Click **Closest**, switch pairs, or select an episode. The replay stretches the full log to nine seconds; the clock displays simulation time.

![Two sampled frames miss 0.354 seconds of modeled overlap.](crossing.gif)

## Reproduce it

Python 3.9+ with the standard library. Run from this directory:

```sh
python3 framecheck.py examples/crossing.csv
python3 framecheck.py examples/crossing.csv --margin 0.25 --html buffer.html > buffer.json
python3 -B -m unittest -v
```

Use a new output filename. Keep index.html beside the script: it's both the demo and the template. Reports embed the supplied trajectories and IDs, so treat the generated file like the source data.

| Pair | Sampled min gap | Swept min gap | Closest time | Contact at zero margin |
|---|---:|---:|---:|---|
| robot / walker | 2.328 m | −0.500 m | 1.000 s | Hidden: 0.823–1.177 s |
| guest / robot | −0.200 m | −0.200 m | 3.000 s | Sampled: 2.833–3.400 s |
| guest / walker | 1.662 m | 1.600 m | 1.750 s | None |

The robot goes east from (−2, 0) to (2, 0) while the walker goes north from (0, −2) to (0, 2) over two seconds. Try inserting the missing frame below after the rows at time zero. The paths don't change. The hidden count should drop from one to zero, while the total stays at two.

```csv
1,robot,0,0,0.3
1,walker,0,0,0.2
1,guest,2,1.5,0.2
```

## Bring your own log

```csv
time_s,agent,x_m,y_m,radius_m
0,r,0,0,0.30
0,h,1,0,0.25
1,r,1,0,0.30
1,h,0,0,0.25
```

- Use elapsed seconds (0–100 million), one planar coordinate frame (each coordinate within ±100 km), and a fixed positive radius per ID (≤10 km). IDs are 1–64 ASCII letters, digits, underscores, periods or hyphens.
- Sort by timestamp. Every instant must contain exactly one row per agent. At least two complete frames and two agents are required. Split runs at resets, teleports or changes in membership. Absent entire frames cannot be detected; check the reported maximum step.
- For [HuNavSim](https://github.com/robotics-upo/hunav_sim), export synchronized pedestrian and robot positions from your simulation. If using ROS 2 [Odometry](https://docs.ros.org/en/rolling/p/nav_msgs/msg/Odometry.html), the pose uses header.frame_id. Transform all positions into a common frame at the corresponding time before export. Do not treat asynchronously logged positions as simultaneous. This is a standalone CSV checker, not a ROS adapter, nor evidence of a bug in HuNavSim's own evaluator.
- JSON goes to stdout. Add `--fail-on hidden` for CI exit 1 when any episode is entirely between samples, or `--fail-on any` to flag every threshold violation. Otherwise a successful run exits 0. Invalid input or file errors exit 2.

## How it works

Let **p** and **q** be relative center positions at successive samples. For **v** = **q** − **p**, minimize the squared norm of **p** + u**v** by projecting the origin onto the segment:

```text
u* = clamp(−dot(p,v) / dot(v,v), 0, 1)    (use 0 when v = 0)
gap = norm(p + u* v) − radius_A − radius_B
```

The line cuts a disc of radius R = radius_A + radius_B + margin in a chord with half-length √(R² − perpendicular_distance²). Clip that chord to the segment to obtain entry and exit times. Adjacent windows touching a shared sample merge per unordered pair. A three-way contact may count three times. Tangencies count, with a 1 nm distance tolerance for floating point. A positive margin (up to 10 km) flags proximity, not necessarily overlap. Reported gaps always exclude the margin.

Work scales with frame count times the square of agent count. The in-memory viewer is for short diagnostic clips. A long sampling gap, curved motion, measurement noise, noncircular bodies or missing timestamps can make the interpolation misleading. The example is synthetic; these are not real-world collision rates. Validate against a higher-rate recording before acting on a finding.
