# Interlock | The ticket belongs to B now

A support assistant opens ticket 42. Its reply times out. Two agents share one lookup, and the late receipt finally appears. The system checks both agents and queues two notifications. Just then, A transfers off the case. B still needs confirmation. **Which phone should light up?**

Run offline, with Python 3.10+ and no packages:

    python3 interlock.py --trace RVABD
    python3 interlock.py --json
    python3 -B -m unittest -v

## The five-event counterexample

R records a receipt and queues work. V revokes A. A and B are each subscriber's last delivery opportunity. D repeats the same receipt. R precedes A, B and D; everything else can move. That leaves 5!/4 = 30 valid orderings, not 30 customers. Compare **VRABD** (checking at receipt is sufficient) with **RVABD** (the same check releases a stale notification). **RAVBD** is a legitimate pre-revocation delivery, not a leak.

| Decision rule | Orders showing A too much | Orders failing to notify B |
|---|---:|---:|
| Check only when joining the lookup | 18 | 0 |
| Recheck when the lookup completes | 12 | 0 |
| Cancel the group when A leaves | 0 | 18 |
| Check each viewer at release | 0 | 0 |

Cross-check by hand: take each of six permutations of A, B and D after R. Insert V before R in six orders. Inserting V after R but before A adds 2 × (1 + 2 + 3) = 12 orders. B is symmetric. All four policies preserve confirmation. See [machine-readable failures](results.json).

## Why test this?

For teams running AI support tools, one shared read and one reliable transaction do not settle who should see a delayed result. Queue an opaque reference, not a ticket body. Preserve the operation record even if a viewer leaves. Resolve the viewer's current access at the last controlled release point. Rechecking at fanout alone only closes six of 18 stale deliveries here.

This is an independent bounded model of a possible composition of Quietline and Afterwrite, **not** a finding about either service in production. One trusted receipt, stable ticket identity, atomic check-and-release and instantly observable revocation are assumptions. Duplicate suppression and persistence are modeled, not storage tests. No network, real tickets, queue crashes, stale policy replicas, or delivered-device recall. Counts are coverage, not incident rates.

Next experiment: one engineer, one day, two local workers and a disposable queue. At halfway, freeze a receiver after fanout and reproduce RVABD with synthetic records. At the end, replay every schedule against the queue, including a stale authorization cache. Require zero post-revocation releases, zero missed authorized notices, one confirmed operation, and record added p95 latency and lookup cost before considering a pilot.
