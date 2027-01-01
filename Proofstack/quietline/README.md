# Quietline | Stop doing the same inference twice

Agents can converge on identical requests at the same moment. Quietline tests the economics of sharing only identical, simultaneously pending computations, including tenant, exact model/version, and policy identity. This is a local HTTP prototype, not a novel coalescing algorithm.

## Run it

Node 24.24.0; no dependencies or network other than local loopback. Native TypeScript execution strips types; tsc not run.

    node --test gateway.test.ts
    node gateway.ts

Six tests include same-key overlap, tenant/version/policy changes, upstream overload, failed shared work and subsequent retry, cancellation of one subscriber without cancelling other subscribers, malformed requests. The benchmark starts actual local HTTP servers, makes three paired 1,024-request bursts in alternating order, measures elapsed latency from request creation (including client-side connection queue), and checks each response. results.json is the measured run; numbers vary between runs.

| Paired run | Naive p95 ms | Shared p95 ms | Naive upstream calls | Shared upstream calls |
|---|---:|---:|---:|---:|
| 1 | 2183 | 281 | 1024 | 80 |
| 2 | 1971 | 249 | 1024 | 64 |
| 3 | 1937 | 331 | 1024 | 83 |

Median p95: 1971 to 281 ms, 7x lower. Median upstream calls: 1024 to 80, 92.2% fewer. 6,144 requests across both methods, all expected output, no rejected burst requests, peak 16 upstream computations in every run.

## Mechanism
An HTTP request carries four exact string fields. The entire tuple is serialized to avoid joining different organization, model/version, policy or prompt identities. There is no similarity matching or persistent cache. A pending promise exists only until the upstream resolves or fails. All waiters receive the same result. New work and queue are jointly capped; pending client handlers are independently capped at 2,048. Request bodies have a size limit. A disconnected client does not cancel shared compute; the result is not written to destroyed response. All subscribers disconnecting does not currently cancel upstream computation. Failed work is removed from the in-flight map; later calls can retry.

## What is and isn't proved

Trace: 16 distinct complete tuples, 1,024 invocations, 256 client sockets, same 16 upstream slots, 30 ms timeout standing in for inference. This intentionally overlap-heavy trace favors coalescing and has no stochastic outputs. Results say nothing about model accuracy, actual provider cost or live throughput. No-dedup workloads gain no upstream savings and incur processing overhead; mixed, nonstationary workload tests are next. Tail latency includes client queueing. Memory/CPU/network capacity and production SLOs have not been characterized.

In production requests must be authenticated and authorized BEFORE joining; client-supplied org and policy strings here are fixture identities, not verified principals. Keying must also include all output-affecting inputs, permissions, model revision, tool state, system prompt, sampling, idempotency and privacy scope. Never silently share a stochastic result or an effectful action merely because the prompts match. Explicit opt-in deterministic operations or verified request identity is the right scope. There is no cross-process sharing, authenticated transport, streaming, per-org quotas, deadlines, cancellation propagation to upstream, crash recovery or hostile slow-client/load testing. Handler cap was instrumented, but its 2,048 threshold wasn't triggered by the 256-socket trace. This is not deployable as-is.

The next experiment should hold out realistic anonymized traffic and compare existing request coalescers, provider caching and no joining, with quality/isolation checks and p95/p99 by tenant. Keep the simpler approach if it wins. A single user's latency gain must not come at another tenant's expense.

## Stress sweep and authorization race (additional independent experiments)

    node sweep.ts
    node --test revoke.test.ts
    node revoke.ts

sweep-results.json contains all 18 runs, each 1,024 real local HTTP requests, same 12ms slow upstream stand-in, same 16 upstream slots, paired modes in alternating order, three repeats. The no-overlap control is important: fewer calls are impossible when every key differs.

| Workload | Naive median p95 | Shared median p95 | Naive median calls | Shared median calls |
|---|---:|---:|---:|---:|
| 1,024 unique complete keys | 817ms | 931ms | 1,024 | 1,024 |
| Same prompt, 128 different permission-scoped complete keys | 829ms | 280ms | 1,024 | 346 |
| Hot 16 complete keys | 841ms | 239ms | 1,024 | 124 |

All 18,432 HTTP responses passed exact identity checks, with no unsuccessful requests on this trace. The unique case was 14% slower in this measurement, and saved zero work. Do not assume that magnitude generalizes beyond these runs. The scoped workload repeats each permission independently; merging by prompt alone would be incorrect.

### A cheap answer can be an unauthorized answer

revoke.ts isolates a race using a deterministic barrier on an ephemeral loopback-only HTTP server. Two cohorts of 64 callers have distinct scopes; all 128 are admitted under valid starting permissions, share exactly 2 upstream requests (126 joins), then one cohort's permission is revoked before the simulated computation finishes. The two implementations have identical keying and work counts.

| Mode | Revoked outputs wrongly released | Revoked denied | Retained correct responses |
|---|---:|---:|---:|
| Check only at start, scope/generation included in key | 64/64 | 0/64 | 64/64 |
| Check at delivery as well | 0/64 | 64/64 | 64/64 |

A fresh revoked caller gets 403 in BOTH modes, so testing only new callers would miss every wrongly released result. Both dedicated race tests passed. The difference is authorization at the point of release, not a different cache key.

This is an intentionally controlled single-process race, not a finding about a named product. It demonstrates the insufficiency of start-only checks under a chosen revocation contract. Real distributed services may see delayed policy propagation; an in-process synchronous check does not provide distributed atomicity. Streaming can emit data before a revocation; already delivered information cannot be recalled. Production requires verified caller identity, an authorization authority with appropriately strong consistency at egress, exact semantics for unavoidable racing deliveries, explicit policy for existing streams, and monitoring. This separate fixture is not an authorization implementation for gateway.ts.
