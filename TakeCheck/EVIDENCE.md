# Where to look next · January 1, 2027

A selected GitHub snapshot, not a global leaderboard. Total stars from each repository's GitHub API record, not recent star velocity, unique users, research votes or buying intent. A star on a driving stack is not a vote for a data-review tool.

| Project | Stars | What people actually do there |
|---|---:|---|
| [openpilot](https://github.com/commaai/openpilot) | 67,011 | [Replay logs](https://github.com/commaai/openpilot/blob/master/openpilot/selfdrive/test/process_replay/README.md) to check whether software changes alter outputs. |
| [PythonRobotics](https://github.com/AtsushiSakai/PythonRobotics) | 31,290 | Study algorithms by running approachable examples. |
| [Genesis](https://github.com/Genesis-Embodied-AI/genesis-world) | 30,607 | Simulate physical systems; even [GPU reproducibility](https://github.com/Genesis-Embodied-AI/genesis-world/blob/main/RELEASE.md) has needed specific fixes. |
| [LeRobot](https://github.com/huggingface/lerobot) | 29,836 | Record, inspect and learn from [demonstrations](https://huggingface.co/docs/lerobot/main/lerobot-dataset-v3). |
| [MuJoCo](https://github.com/google-deepmind/mujoco) | 19,497 | Simulate contact and dynamics. |
| [openpi](https://github.com/Physical-Intelligence/openpi) | 15,137 | Adapt and run robot policies. |
| [Rerun](https://github.com/rerun-io/rerun) | 12,077 | Inspect synchronized robot logs, images and signals. |
| [LeRobot Doctor](https://github.com/jashshah999/lerobot-doctor) | 53 | Check data quality including timing and frozen signals. |

**Why start with number four?** A collector explained why they can't inspect every demonstration, and another builder reported the same problem in [issue 3760](https://github.com/huggingface/lerobot/issues/3760). There's even an [open implementation](https://github.com/huggingface/lerobot/pull/5531) proposing episode rankings. The small star count of a dedicated diagnostic tool is a reason to test this as an addition to an existing workflow before betting on a standalone business.

## A test worth failing

1. Ask three independent collectors to walk through the last recording they rejected or rescued. Ask to see the tools they used. Stop if none has a recurring review bottleneck. No interviews have been conducted yet.
2. With permission, collect two tasks and hold out a third. Two independent reviewers label mistakes and unusual successes from original footage, adjudicating disagreements before ranking. Keep private data local. Never infer success from motion alone.
3. Freeze parameters first. Pilot 20 reviewers, randomized order, distinct matched sets per condition, 90 seconds per set including time to open the original viewer. Compare random, top scores, top scores without overlap, the team's usual diagnostics and TakeCheck. Keep labels and method identity hidden.
4. Main outcome: confirmed issues found per minute. Also count mistaken rejection recommendations for valid recoveries, time to first verified problem, and disagreement. Analyze paired reviewer differences with uncertainty; do not treat frames as independent people. The pilot is not powered to establish a population-wide effect.
5. Proceed only if the point estimate improves on the strongest comparator by at least 20% with no observed increase in mistaken rejection of rare successes. Replicate before claiming improvement. If tied, ship only the simpler method. A generic cleanup score is not a reason to retrain a robot.

Proposed costs: 20 × $25 = $500 participant payments, plus approximately 16 staff hours for recruitment, annotation and review at a yet-to-be-agreed rate. Use an existing laptop and local datasets; no GPU or hosted inference required. Budget about two hours per month to track schema changes initially. Two to three weeks after access. No spending, partnerships or customer commitments assumed.
