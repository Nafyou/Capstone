# Experiments in robot learning

**[Between Frames](BetweenFrames/)** · 256 simulated robots, two identical endpoint logs. Pick one extra frame. Can you tell which swarm overlapped? Try the [agent tool](BetweenFrames/probecheck/) or check the [proof](BetweenFrames/proof/PROOF.md).

**Would you clear this crossing?** One robot, one pedestrian. The two snapshots look fine. The missing 354 milliseconds change the answer.

![Synthetic replay of two apparently clear snapshots with a missed overlap between them](FrameCheck/crossing.gif)

[Close Call](CloseCall/) is the interactive version. Download this branch and open `CloseCall/index.html` locally. Try 1 Hz and 1.5 Hz. More frames can still miss the event if their timing shifts.

## Reproduce the experiments

Each one comes with a small scenario, executable code, and tests. Everything runs on CPU. No hardware, real customer data or account required.

| Start with a question | Run from its folder | What surprised us |
| --- | --- | --- |
| [Can two safe-looking frames hide a collision?](FrameCheck/) | `python -m unittest` · open `index.html` | A pair over 2 m apart at both samples can overlap in between, under linear motion. |
| [How do you spend 24 simulator calls?](CrowdProbe/) | `python -m unittest` · open `replay.html` | A simple braking-distance heuristic beat the adaptive search on this synthetic crossing problem. |
| [What should a calibration agent try next?](Tracelet/) | Install NumPy per README, then `python calibrate.py` | In this toy gripper the agent probes the finger without the sensor first. |

## What this is, and isn't

These are small, independent experiments developed with AI coding agents. No claim of physical safety, hardware performance, or a benchmark win over another simulator. Try changing the motion assumptions or controller before trusting a result. The fastest useful contribution is a counterexample with a seed, expected outcome and observed outcome.
