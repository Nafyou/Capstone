# What happens when releases share the same operator desk?

ShiftGlass's existing release-level replay is useful when the releases were alternative versions or ran with separate support teams. A mixed rollout creates a different question: does one release's workload delay the other?

Use the very same six-column CSV with a **genuine common observation clock**. Do not align two independent experiments to time zero just to satisfy this requirement. The tool cannot verify the clock, robot continuity, service resources or whether the same intervention demand would persist under a different staffing arrangement.

```sh
node pool.cjs --demo
node pool.cjs --demo --operators 2 --isolated-per-release 1
node pool.cjs your-concurrent.csv --common-clock --operators 2 --isolated-per-release 1 --json
node --test pool-test.cjs
```

## Three distinct comparisons

- **Shared:** FIFO across both releases, one pool of N continuously available interchangeable operators.
- **Alone:** replay each release with the other removed, holding shared capacity N fixed. Compare each task's waiting time to itself. The difference is the model's cross-release delay, not observed causation.
- **Isolated:** each release gets M operators, separately. There are 2M total slots. Compare with N=2M for matched simultaneous capacity; the same staffed hours follow only if each desk is available throughout the same observation window. N=1 versus 1+1 is *not* a matched-capacity comparison.

Service durations, recorded completion, request times and total human service time never change. Zero assistance bypasses the queue; ties follow input row order. Replays have no shifts, priorities, skills, retrials, dispatch overhead or abandonment.

## Synthetic examples

A new release requests 60 seconds of assistance at time 0; the old release requests 20 seconds at time 1. With one shared operator, the old release waits 59 seconds. If each release is alone with one operator, both wait 0. Two isolated one-person desks also yield zero, but double staffing slots; shared two operators yield zero at matched capacity.

Now put **two** new tasks at t=0 (60 seconds each). With two shared operators, the old task at t=1 waits 59 seconds. With two isolated one-person desks the old task waits zero, while the second new task waits 60 seconds. Thus even matched pooled staffing can redistribute waiting between releases.

Finally, put 20 zero-assistance requests in the old release. Its all-task p95 wait is 0 although the assisted task still waits 59 seconds. Look at assisted-only p95 and paired cross delay, not only aggregate p95. These are manufactured examples proving behavior, not observed customer outcomes.

JSON output includes each preserved task, assistance timestamps, wait under each arrangement, paired differences, and per-release summaries. The CLI default human-readable report is intentionally explicit about capacity and unchanged historical outcomes.
