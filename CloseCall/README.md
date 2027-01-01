# Close Call

**Would you clear this robot?** Two snapshots show plenty of space, but the discs overlap for about 354 milliseconds. Give someone the controls and ask them to find a higher sampling rate that makes contact *harder* to detect.

Open **index.html** locally with **style.css**, **app.js** and **data.js** beside it. No build, dependencies, telemetry or network access. Built with AI coding agents for Nafew Mustafa's robotics lab demos.

## Two different experiments

1. **Can the evaluator miss a collision?** The opening scene is exactly the first straight segment (0–2 s) of the robot and walker in [FrameCheck's synthetic CSV](../FrameCheck/examples/crossing.csv). The guest and later segments are deliberately excluded. The SVG is a schematic at 88 units per metre; circles, not decorative sprites, define footprints. The center distance is √8 |t − 1|. Subtract both radii to get the signed gap. At 0.5 Hz (endpoints only) that gives a sampled minimum of +2.328 m versus a continuous minimum of −0.500 m. At 1 Hz we see the midpoint, at 1.5 Hz we miss it again. Changing sample rate or robot radius is a counterfactual. A straight segment is an assumption, not a reconstruction of real motion.
2. **Which cases should the evaluator run?** [CrowdProbe's results](../CrowdProbe/results.json) supply 32 matched pools × 4 selectors. Each selector gets 24 simulator calls from 192 candidates per pool. The second panel recomputes means from the per-pool contact counts, not rounded figures; it does not rerun the simulator or use the first panel's sliders. Braking estimate, adaptive, uniform and fixed found 727, 205, 142 and 129 contacts respectively in 768 evaluations each. Search yield is neither population risk nor a count of unique defects. Braking was added after observing the others. A stronger test would freeze selectors and evaluate fresh pools with unseen motion dynamics.

## Check the evidence

Run `node check.cjs` with Node 20+. It executes the scripts referenced in index.html in order against a minimal DOM test double, checks both decisions, replay and reset, tests 372 parameter combinations against an independent parity formula, then checks 32 pools and their means. With sibling FrameCheck and CrowdProbe source folders it also checks the embedded rows against their source files. This is a numerical and interaction smoke test, not visual or hardware validation.

Data layout in data.js: [time, id, x, y, radius] in seconds and metres; contact counts per trial in [physics, adaptive, uniform, fixed] order.
