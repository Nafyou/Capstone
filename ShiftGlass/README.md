# ShiftGlass · assistance pressure and release review

![Synthetic queue replay comparing identical staffing levels for two releases](shiftglass.gif)

*Calculated synthetic example; the numbers are stopped robot-minutes (′). The staffing control changes 1 → 2 → 8. Generated offline from the same core model via `python render_gif.py`.*

A fleet may request the same amount of human assistance in a day, yet stall for much longer if the requests arrive together. A successful release can also hide failures under a fast average. ShiftGlass is an offline, vendor-neutral local analysis station: it reconstructs a queue for each release independently, then compares completion outcomes, the long tail, and human effort per successful task.

Open **dist/index.html** directly, no build, account, network, upload or server. JavaScript runs locally; only files deliberately selected for import are read. The demo opens the built-in synthetic data. Browser rendering is not needed for numerical tests:

```sh
node test.mjs
```

See [AUDIT.md](AUDIT.md) for the service audit, [DEMO.md](DEMO.md) for the wordless interface, and [PAYBACK.md](PAYBACK.md) for the separate ownership-cost and payback analysis. Download the example from the document icon or use [example.csv](example.csv). The fixture is **synthetic**, not measurements from a vendor or physical robot.

## What a perfect success rate can hide

![Two equally successful shifts, 28 fewer late jobs on the second](comparison.svg)

Every kit job in both shifts succeeded. The evening of July 28 had 88 of 116 jobs on time; the morning of July 29 had 116 of 116. A dashboard reporting only task success would make these shifts indistinguishable. Each mark is a genuine job, grouped by outcome, not in time order. These are two observed runs in the KTH MoRoOp laboratory dataset; they do not establish why the difference occurred or prove an intervention worked. [Data: Klein et al., CC BY 4.0](https://huggingface.co/datasets/Self-Organizing-Production-Logistics/MoRoOp/tree/f453772c9d209988df2f171bb3e5a5f3443d9fa5). See [the deadline audit](DEADLINES.md) and [pool experiments](POOL.md).

**Across all nine shifts**, 144 of the 190 late successes were already past due when they started. Check the time before motion as well as the motion itself. The [dataset paper](https://arxiv.org/abs/2610.02428) describes the generated deadlines.

The browser compares two **independent** queues. If software versions share a support team, use the [shared-desk CLI](POOL.md) with concurrent logs instead. Neither replay predicts new completion outcomes.

## Common schema
Exactly two release identifiers, one task per row, comma-separated UTF-8 with header (quoted strings supported). Input order breaks simultaneous-request ties. All numeric fields are finite, nonnegative seconds, at most 1e9. The parser caps input at 20,000 tasks / 4 MB in the UI.

| Column | Required meaning |
| --- | --- |
| release | Categorical release identifier. First seen is Ⅰ, next is Ⅱ. |
| robot | Robot identifier; repeat for multiple tasks on the same robot. |
| request_s | Time assistance requested (common origin, per release). For unassisted task, use task start. |
| service_s | Direct human assistance duration in seconds; 0 means no assistance. |
| completed | 1 for externally validated completion, 0 otherwise. This is the supplied label; ShiftGlass does not validate success itself. |
| task_s | Task duration **from the request/start anchor**, excluding queue waiting but including human assistance. Must be ≥ service_s. |

If pre-assistance task time is important, retain it in a separate record or redefine/reprocess the anchor consistently; the visual model doesn't infer it. Input records should describe comparable task mixtures and workloads; denominator and sample sizes matter. The station cannot infer whether failures could be prevented with more staffing.

## Formulas / assumptions
- FCFS deterministic queue, 1–8 identical helpers. On each release independently, process requests in increasing request time; break ties by input order. Choose the earliest available helper (lowest helper number breaks availability ties). Assisted start = max(request time, helper availability). End = start + service. No assistance consumes no helper time and introduces no wait.
- Per task wait = assisted start − request; task downtime = wait + service. Stopped **robot** time = union of the assisted intervals per robot, summed over robots; overlapping duplicate robot intervals are not double counted. The stacked bar still shows summed task wait and labor, before union; a warning icon marks a discrepancy. Overlapping task episodes may indicate log ambiguity: investigate them before making staffing recommendations.
- Completion rate = count of completed=1 / all rows. Failure = 1 − completed label. Changing staffing does **not** alter these labels.
- Human seconds per success = total service seconds across all tasks, including failed tasks, divided by validated successful-task count. Undefined when zero successes: display a dash, omit the scatter point. Under this no-abandonment model, human labor doesn't change when staff increases.
- Tail = nearest-rank p95 of wait-inclusive task time across **all** tasks (including failures), rank ceil(0.95N). For failures, task_s is elapsed duration until termination. It is explicitly not success-only latency. The core additionally computes p95 among successes for separate analysis.
- Scatter x = human seconds per successful task; y = p95 all task seconds, lower-left preferable. Strict two-metric dominance means ≤ in both, < in at least one. Equal or missing outcomes do not dominate. Completion and failure are separate dimensions. Never infer a globally better release solely from a Pareto point.
- The replay cursor is accelerated simulation time, not wall-clock observed measurements. A pictogram depicts a task episode (not a camera or robot pose). Running, future, waiting, assistance, validated completion and failure have distinct visual states. Large queues show counts + sampled status pictograms, not every robot. Timeline starts with earliest supplied request across both releases.
- Export produces computed per-task CSV: input columns plus operator (blank if no help), assisted start/end, wait, task downtime and wait-inclusive total. Identifier cells beginning with formula-like characters receive an apostrophe prefix for spreadsheet safety; original source remains untouched. Aggregate robot downtime can be reconstructed by union. No web requests.

## Synthetic result
12 one-minute calls spaced 5 minutes apart (Ⅰ) versus 8 one-minute calls simultaneously (Ⅱ), separate FCFS queues, 1 helper. Key output, in stopped robot-minutes:

| Helpers | Ⅰ steady | Ⅱ burst |
| --- | ---: | ---: |
| 1 | 12 | 36 |
| 2 | 12 | 20 |
| 8 | 12 | 8 |

With one helper, burst wait = (0+1+2+3+4+5+6+7)=28 min and labor 8 min, totaling 36. Steady wait 0, labor 12 min. Thus less work can produce 3× as much downtime. Fixture release lengths differ, and one failure is assigned to each release to illustrate outcome metrics. Completion rates are 11/12 and 7/8; p95 includes termination of failed tasks, 120 s and 520 s at one operator. Human seconds per success are 720/11 and 480/7. Different task mixes prevent causal release-performance comparison; consider equivalent exposure/task counts for real tests.

## Heilmeier questions

1. **Problem:** A robot fleet may have enough human service capacity by the daily average but still experience long bursts of stopped robot time. Teams also struggle to see the tradeoff between successful tasks, failures, tail latency and supervision effort before changing staffing or releasing software.
2. **Current practice:** Operators review fleet incident logs, time-to-recovery summaries, spreadsheet averages and queue dashboards. Labor-only accounting omits waiting; average arrival rates omit burst shape; Erlang-style queue estimates depend on stochastic assumptions that a trace-driven replay need not make. Dedicated fleet-management platforms may already include detailed incident timelines and simulation. Use an existing system when it provides equivalent evidence; this is not a claim of algorithmic novelty.
3. **Approach:** Start with a common task/assistance CSV, replay each release under equal hypothetical staffing with exact deterministic service times, expose wait+assist separately, and show two-dimensional tail/effort tradeoffs alongside observed completion labels. This makes a counterfactual inspectable, portable and reproducible without a vendor integration.
4. **Who cares:** Fleet supervisors, research teams, integration engineers, robot operators and finance leads considering staff coverage and reliability. Potential benefits are lower idle time, quicker triage and better release discussion. No field cost savings or training improvements have been measured.
5. **Risks:** Log anchoring, mislabeled tasks, changing task mix, overlapping episodes, non-FCFS triage, staff specialization, external delays, abandonment, operator breaks and staffing-dependent failure rates can invalidate the replay. Export isn't evidence of physical or safety validation. A two-axis Pareto plot omits other dimensions and causal confounders.
6. **Cost:** Offline prototype with standard browser, no paid infrastructure or API calls. Proposed pilot: 20 review sessions × 30 min, $25 participant compensation each = $500 before facilitator effort, plus consented trace preparation. Hardware/safety review and live operational validation are separate, cost unknown.
7. **Timeline:** Synthetic fixture and source available now; 2–3 weeks proposed to collect permitted representative logs, run a pre-registered pilot, compare alternative baselines. Production systems need privacy, operational validation and security review.
8. **Tests:** Midpoint: independently reproduce 12 vs 36 min, tie-order behavior, per-helper non-overlap, same-robot union, zero assistance/success cases, CSV import/export, and comparisons on generated burst traces. Final: compare actual operator workload/replay against service-only and periodic-average baselines with real consented logs. Evaluate forecast error, decision time, staffing decisions, outcome coverage and whether human experts detect discrepancies. Stop if the analysis fails to predict actual waits or doesn't improve operator comprehension.

## Limits and safety
No robot connection, controls, trajectory or motion planner. The tool is not a staffing prescription or proof of safety; it reconstructs a restricted scheduling model for analysis. Use one consistent meaning of time and completion, match workloads, include failed tasks and review the assumptions. The sample is deliberately constructed, not a random representative dataset. Keep sensitive reports local and anonymize before sharing.

Numerical and mocked DOM entrypoint tests are provided. The mock validates script interactions, not actual browser appearance, screen reader output or touch behavior. Real-world performance, real data integration and user comprehension not tested.
