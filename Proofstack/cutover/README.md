# Cutover | A revoked document should not wait for a refresh

Imagine a support agent looking up a customer policy while a replacement index is halfway built. One policy has already been withdrawn. Should the agent wait, see yesterday's permitted documents, or risk piecing together two different policies?

## Reproduce locally

Python 3.9+, standard library only. From this directory:

```sh
python3 -B cutover.py --test
python3 -B cutover.py --output results.json
```

Three tests check scope filtering, withdrawal and publication. The second command prints one JSON record per mode and writes the [full run](results.json). For a short run, use `python3 -B cutover.py --rounds 3 --per-reader 8`.

## What the reader sees

The fixture starts with 10,240 synthetic documents split by 16 tenants and two access scopes. A writer refreshes 24 distinct buckets, aborting eight times before finishing. In each round four threads issue 128 lookups each. Each lookup returns the top ten documents ranked by token match and a deterministic tie-breaker. After each round another 17 probes check the final state.

| Strategy | Mixed versions / 12,288 queries | Revoked hits | Old-only on 8,192 successful refresh queries | Wrong version after refresh / 408 probes |
|---|---:|---:|---:|---:|
| In-place, deletion deferred | 12,288 | 6,480 | 0 | 136 |
| Lock + deny list | 0 | 0 | 0 | 0 |
| Snapshot + deny list | 0 | 0 | 8,192 | 0 |

The lock makes readers wait for the writer. The snapshot lets them finish against the old index, applying the new deny list before ranking. Both protect the withdrawn document in this schedule; neither makes the next version available before publication. No cross-scope hits occurred in any mode.

## Boundaries and next test

This is a forced interleaving, not an estimate of incident frequency. The in-place control deliberately defers deletion and mixes versions, so the experiment does not credit snapshots alone for access control. Unlocked readers finish before publication; locked readers encounter a deliberate 20 ms pause. Latencies are diagnostic only. Aborts skip publication, not process crashes or power loss.

Next: vary the revocation time while a query is already active, recheck authorization before returning results, and test with a transactional backing store and real vector retrieval. Compare freshness and latency under identical arrival schedules before drawing performance conclusions.
