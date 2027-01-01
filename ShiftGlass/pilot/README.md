# ShiftGlass | Is a faster robot worth testing?

**144 of 190 late deliveries had already missed their deadline when the job started.** Even an instant robot could only fix the other 46 if start times stayed put. Before tuning motion, inspect what happens between release and start.

## Run locally

Python 3.9+, standard library for CSV. No accounts, telemetry or raw job output.

```sh
python3 budget.py example.csv --advance-s 2 --cut-pct 25
python3 test_budget.py
```

The synthetic sample has seven jobs: one on time, one failed and five late. Of the five, one benefits only from starting earlier, one only from shorter execution, one from either, one requires both and one stays late. **Four, not five, meet the deadline under both changes.**

Export a scoped CSV locally with exactly this header:

```
job_id,outcome,release_us,start_us,due_us,finish_us
```

Use unique anonymous IDs (1–80 ASCII letters, digits, underscores or hyphens), SUCCESS or FAILURE, and integer microseconds (1–18 digits, nonnegative) on a common clock. Include failures. Reject the entire input if a timestamp is missing, release > start, start > finish, or an ID repeats. Deadlines before release are allowed but cannot be met. Check clock alignment and missing jobs separately. Don't commit customer traces. Review small-group aggregates before sharing.

For each late success, the time needed is finish minus due. Advance by at most the specified whole seconds (0–604800), never before release. Independently remove the specified whole percent (0–100) of start-to-finish duration. Count a match when the saved time covers the gap exactly or better. The combined count tests both changes on each job, never sums overlapping groups. Independent ceilings remove the entire respective interval.

## Public benchmark

Optional: install PyArrow and put the nine jobs files from the [pinned MoRoOp release](https://huggingface.co/datasets/Self-Organizing-Production-Logistics/MoRoOp/tree/f453772c9d209988df2f171bb3e5a5f3443d9fa5) together in one folder. The adapter selects kit supply only. Check the revision yourself; the reader checks count and schema, not hashes.

```sh
python3 budget.py /path/to/jobs --moro --advance-s 120 --cut-pct 25
```

Of 1,038 kit jobs, 840 succeeded on time, 190 succeeded late and 8 failed. Among those 190:

| Independent timing change | Late jobs that would meet deadline |
|---|---:|
| Start at release, duration unchanged | 190 |
| Instant execution, start unchanged | 46 |
| Start up to 120 seconds earlier | 31 |
| Cut execution duration by 25% | 14 |
| Both bounded changes | 44 |

All 14 are already among the 31. Another 13 need both changes. **146 still miss.** These are illustrative limits, not cost-matched interventions. A faster robot could free capacity for subsequent jobs, which this model cannot see. Earlier starts could require unavailable robots or materials. The data come from a lab with generated arrivals and deadlines. This is not a dispatch plan, cause diagnosis, or savings forecast.

Source: Jan-Felix Klein and Yongkuk Jeong, KTH, MoRoOp, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). New aggregate calculations by ShiftGlass. No source rows redistributed.

## Proposed pilot: $500 fixed, one site, one week of logs

A price to test, not a sale. One analyst, an existing laptop, no hardware purchase, subscription or billing. Budget four analyst hours and 30 minutes with a site lead over two business days after a valid export. At midpoint, reconcile counts and five jobs with the lead. At delivery, leave a reproducible aggregate report, two site-chosen scenarios, and one next experiment or a reason to stop.

A completion dashboard tells the lead what arrived. The deadline audit tells them what arrived late. This report tests whether a proposed improvement could even close the gap. Success means the lead can rerun the numbers and identify a specific change to test or rule out. Validate any operational gain on comparable future shifts, tracking failures and on-time deliveries together.
