# A shift, not a leaderboard

**Illustrative workflow.** A school coordinator files an order. Support receives a timeout. Someone checks the order history, finds no entry yet, pings purchasing and waits for confirmation. The original worker goes off shift. A supplier receipt arrives late. The new worker needs that evidence, but the old worker may no longer be allowed to see it. This is a scenario for discovery interviews, not an observed school incident.

## The eight investment questions

### 1. What should change?
Let a working team resolve an interrupted action without guessing, duplicating work, or re-sharing restricted information. Give them a useful answer even when that answer is “we cannot tell yet.”

### 2. What already works?
[Go singleflight](https://pkg.go.dev/golang.org/x/sync/singleflight) suppresses duplicate in-flight work. [Qdrant aliases](https://qdrant.tech/documentation/manage-data/collections/#collection-aliases) can switch collections atomically. [Zanzibar](https://research.google/pubs/zanzibar-googles-consistent-global-authorization-system/) is a much stronger example of production authorization consistency. [Stripe](https://docs.stripe.com/api/idempotent_requests) supports safe retries under defined conditions. [Fern Agent](https://buildwithfern.com/post/building-fern-agent) shares tools across interfaces. Teams should start with these kinds of existing controls. None is being accused of an error.

A team using them still has to decide which requests may share a result, what counts as authoritative absence, how long a retry key works, whether an issued answer may still be read and who takes an unresolved case. Interview people doing that work before writing a connector.

### 3. What is different?
Make three comparisons in one review: identical requests with different readers, identical timeouts with different committed outcomes, and identical receipts with different current audiences. The bounded checker enumerates every allowed order in its tiny model instead of sampling the happy path. The pieces are familiar. The proposed product is a portable test a team can run **against its own handoff policy**, not a replacement for its queue, index or permissions service. These are separate experiments, not a deployed integrated stack.

### 4. Who benefits, and how much?
First buyer hypothesis: a support engineering lead responsible for agent actions that cross two services. Ask for 20 de-identified resolved incidents and the existing manual playbook. Compare blinded decisions with and without an evidence view, alternating order. Target at least 30% less median active investigation time without extra duplicate actions, incorrect releases, or missed work. Record escalation and wait time separately. No worker rankings.

### 5. Where could it fail?
If requests are unique, coalescing may be overhead. If an answer must be current, use a transaction or block instead of a stale snapshot. If the provider cannot prove a request is settled, “not found” is not permission to retry. A per-recipient check in a model is not atomic distributed authorization. Streaming, delayed revocation, network partitions, clock uncertainty, and operator error require new trials. If a native tool already covers the real incident, keep it.

### 6. Cost and business test
No paid model or cloud resources are required to reproduce the lab. For a proposed pilot, cap one engineer at 8 hours and one independent reviewer at 2 hours. At a planning rate of $60/hour each plus up to $50 for isolated compute, internal cost is at most $650 under those assumptions. A proposed $900 fixed replay review leaves $250 before sales, tax, ongoing support and overhead. No quote, customer, or revenue yet. Recurring service makes sense only if releases repeatedly introduce measurable regressions. A buyer must see more value than the price.

### 7. Time
Allow five working days after permission and suitable traces arrive: one day to document the real workflow, two to adapt fixtures, one to run paired trials, one to review misclassifications with the operator. Do not ship a live write path in this trial.

### 8. What earns another week?
Midpoint: replay one known failure and one clean control without production access. Have a second engineer reproduce both. End: compare outcomes on held-out cases against the existing workflow, disclose every unresolved decision, labor shifted to others and all false blocks. Stop if a simple checklist performs equally well. Twenty incidents can reject a weak pitch but cannot certify safety.

## Per-project decision cards

- **Quietline:** Start with independent calls versus standard coalescing. Add release checks only for shared reads with changing access. Buyer: platform team. Risk: all-unique traffic. Allocate 2 engineering hours within the pilot. First replay identical keys, then revoke one cohort. Pass only with zero incorrect releases and all retained replies. Track added latency at the same concurrency.
- **Cutover:** Compare a locked reader with a snapshot plus immediate withdrawal list. Buyer: knowledge operations. Risk: stale guidance. Allocate 2 hours. First interrupt a build, then score mixed, stale and withdrawn hits separately. Use locking if old answers are unacceptable.
- **Afterwrite:** Compare supported provider retries and ordinary fallback with evidence-first recovery. Buyer: operations lead. Risk: shifting uncertainty to staff. Allocate 2 hours. First interrupt a worker after a recorded commit; then measure duplicate, skipped and unresolved outcomes and time to close. Require a clear human owner for exceptions.
- **Interlock:** Compare frozen audience lists with per-recipient checks. Buyer: workflow owners. Risk: the model omits a real race. Allocate 1 hour. First reproduce the smallest failing trace, then replay independent event orders. No permission violations or lost authorized deliveries in scope.
- **ExampleDiff:** Compare schema validation with independent behavioral examples. Buyer: API maintainers. Risk: stale or circular expectations. Allocate 1 hour. First prove the shape is unchanged, then show the owner can alter the expected behavior without changing the checker.
