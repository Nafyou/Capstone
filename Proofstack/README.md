# Proofstack
<img align="right" width="175" src="stage/kit.svg" alt="A blue classroom robot in its shipping box">

### Did I just order the kits twice?

Ms. Rivera has enough money for one class set of robot kits. She clicks Buy. The page freezes. If she orders again, she might pay twice. If she walks away, her students might have nothing to build on Monday.

**Try it:** open [stage/index.html](stage/index.html) locally with its sibling files. Pick **Retry order** to see the two possible outcomes. Now try **Check receipt**, hand off the case, change shifts and simulate the original receipt arriving. [Why we designed it this way](DESIGN.md).

**A receipt can still be valid after the right to read it expires.** Keep those decisions separate.

<br clear="right">

![Animated diagram of the two access groups during a permission change](pressure.gif)

This is an independent fault lab built with AI coding assistance. The story is fictional. The HTTP traffic, SQLite transactions and worker termination are real local experiments. The supplier, documents, policy events and inference work are synthetic. Nothing here measures a production model, vendor or customer.

## Spend 90 seconds here

The browser is a teaching model; the raw trials run separately below. If reading the source, start with [the five-event trace](interlock/interlock.py). Move one event and watch the correct audience change.

| Question | Try it | What the fixture actually showed |
| --- | --- | --- |
| Can a burst share work without sharing access? | [Quietline](quietline/) | 1,024 requests on 16 hot keys: median upstream calls 1,024 → 124 in the 12 ms sweep. All-unique traffic saved nothing and got slower. |
| Can we withdraw a policy during an index rebuild? | [Cutover](cutover/) | 12,288 forced-overlap queries per strategy. Locks and guarded snapshots both prevented mixed versions. Only one kept serving old answers throughout staging. |
| Did a lost reply buy a second kit? | [Afterwrite](afterwrite/) | 1,200 actions per strategy. Evidence-based recovery avoided 720 duplicate effects versus blind retry, but left 240 unresolved, half actually missing. |
| Can we deliver the late receipt to just the right person? | [Interlock](interlock/) | Checking the audience at notification scheduling failed in 12 of 30 allowed event orders. Checking each delivery passed the bounded model. |
| Can a valid example give bad instructions? | [ExampleDiff](examplediff/) | One unchanged numeric parameter meant either zero results or all five. Both passed the subset schema check. |

## Why the middle case matters

Two requests sign in before a policy changes. A fresh caller who has lost access is correctly refused. That test passes in both implementations. Now hold the first requests open, withdraw access for one group, then finish the shared computation. In the [controlled race](quietline/revocation-results.json), the admission-only implementation returned 64 answers it should not have delivered. Rechecking at release withheld all 64 and kept all 64 authorized responses. Both performed the same two simulated upstream calls.

The transferable idea from [Heuristica](https://nafyou.github.io/heuristica/#loop) is an experimental habit: hold one observable fixed and change only the decision you want to expose. No claim of new mathematical results.

## Reproduce from the project directory

Linux, Python 3.10+ and Node 24. No API keys or package installation. HTTP tests bind only to loopback. Afterwrite intentionally terminates **its own disposable child process** during the benchmark. Run locally, not inside a production service.

~~~sh
(cd quietline && node --test gateway.test.ts revoke.test.ts && node revoke.ts)
(cd cutover && python3 -B cutover.py --test && python3 -B cutover.py)
(cd afterwrite && python3 -B -m unittest discover -v && python3 -B afterwrite.py benchmark)
(cd interlock && python3 -B -m unittest discover -v && python3 -B interlock.py --trace RVABD)
(cd examplediff && node --test lab.test.ts && node lab.ts)
# Optional timed experiments; durations and upstream call counts vary:
(cd quietline && node gateway.ts && node sweep.ts)
~~~

See [the field plan](FIELD.md) for prior art, tradeoffs, economics, independent tests and reasons to stop. No real purchases. No live employer integration or finding about a specific service.
