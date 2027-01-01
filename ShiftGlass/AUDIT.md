# ShiftGlass: offline release review

A robotics team supplies two comparable release traces. Deliver a CSV sensitivity audit of assist queueing, human service burden and observed completion. The goal is to help the team find which release warrants closer inspection, not to tell them how many humans to employ.

```sh
node audit.cjs --demo --threshold 120 > demo-audit.csv
node audit.cjs ./example.csv --threshold 120 > example-audit.csv
node --test audit-test.cjs
```

Node only, no external dependencies or transmission. Use a new output filename; shell redirection can truncate any existing file. The demo is synthetic. The threshold is **required** and is the customer's chosen maximum p95 additional assist-queue wait, in seconds.

## Data and delivery
* Exactly two release identifiers, anonymized robot identifiers, one row per task with `release,robot,request_s,service_s,completed,task_s`. Request time is seconds from a consistent local origin within each release, service time is actual human assistance duration (zero when none required), completed 0/1, and task duration includes service but excludes queue delay. Customer must consolidate only tasks consistent with this one-assistance model.
* Validate 1–20,000 rows, unique release cohorts, timing units, no negative durations, match completion labels and assess representativeness; the shared simulator enforces schema checks but cannot validate collection semantics or matched workloads. Ask team to explain any overlap of tasks on one robot and omitted failed tasks.
* Return 16-row CSV (8 possible operator counts x 2 releases), a short interpretation and assumptions. The CSV reproduces from the customer's local source and selected threshold. Keep data local and share only approved summaries; use neutral release aliases (formula-like identifiers are escaped).
* Suggested acceptance: customer can reproduce all 16 comparisons, and independently reconcile queue timestamps from five known tasks; inspect differences before trusting counterfactuals. Deliver testable arithmetic first, not a claimed savings estimate.

## Fields
`p95_queue_s` is nearest-rank p95 additional queue delay across all tasks, including zero-service tasks. `p95_assisted_queue_s` shows the assisted cohort separately, or blank if none. `service_s_per_success` divides all human service seconds, including unsuccessful tasks, by observed successes; blank means no successes. `completion_rate` is observed successes / task count. The reduction columns show arithmetic change from one operator and from immediately preceding count. Lowest tested count satisfying the threshold, or blank if none, is descriptive, **not a staffing recommendation**. It considers only all-task p95; assisted-task tail may differ. For demo release II, a 120-second threshold is met at 3 operators in the modeled queue, not a deployment decision.

## Limits
Replay assumes fixed arrivals, fixed service durations, fixed completion labels, FIFO and exchangeable operators. No breaks, skill mix, fatigue, causal outcome changes, new task generation, feedback from earlier delays, or physical timing guarantees. Completion rate and service burden are mechanically invariant to staffing in this model. Small batches yield unstable tail statistics. No queueing result proves that a release is more autonomous or less costly. Real deployment needs observed matched workloads, safety constraints, availability guarantees, operating costs, and prospective validation with the team's own logs.
