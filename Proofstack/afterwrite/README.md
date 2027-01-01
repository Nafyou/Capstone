# Afterwrite

**The call timed out. Did the purchase happen?**

A tool-using assistant can die after a vendor commits a side effect and before recording the receipt. Retrying can do the same thing twice. Not retrying can leave work undone. This offline, standard-library Python experiment makes the dilemma visible instead of reporting an imaginary universal exactly-once guarantee.

## Reproduce

On Linux with Python 3.10+:

```sh
python afterwrite.py benchmark
python -m unittest discover -v
```

The benchmark creates fresh temporary directories containing separate client and mock vendor SQLite databases; WAL and FULL synchronization are enabled. Each strategy executes 1,200 distinct logical actions with the same balanced fault fixture. It spawns a worker and **kills the process with SIGKILL** after action 251's vendor transaction commits but before the local confirmation. The parent then opens the databases cold, checks both sides of that boundary, resumes pending work, reconciles uncertain work and delivers delayed first receipts in reverse order, twice each. The evidence policy is restarted again and checked for unchanged metrics. No services or dependencies, credentials, or network access required.

### The alternative policies

- **Blind retry:** resend every uncertain call without a stable idempotency token.
- **Idempotent retry:** reuse a stable token where supported by the vendor; blindly retry where unsupported.
- **Evidence-gated:** reuse the stable token where supported. For an unkeyed call, ask the mock vendor for an authoritative observation. If present, save receipt; if settled absent, retry; if unknown, stop and preserve the uncertainty. Late authenticated receipts can clear uncertainty. In a real API this requires a connector that binds receipts to local operation identity.

"Settled absent" is deliberately strong: a negative search result isn't enough. It means the old request **cannot commit later**. Eventual consistency alone cannot provide this evidence.

## Result, after delayed receipts

| Policy | Duplicates | Missing effects | Confirmed | Unresolved | Of unresolved, actually committed |
|---|---:|---:|---:|---:|---:|
| Blind retry | 720 | 0 | 1,200 | 0 | 0 |
| Idempotent retry | 480 | 0 | 1,200 | 0 | 0 |
| Evidence-gated | 0 | 120 | 960 | 240 | 120 |

False success claims (confirmed despite no effect): zero for all three. Claims of completion with duplicate effects: 720, 480 and 0. Before delayed evidence arrives, evidence-gated has 840 confirmations; the eventual 960 confirms that waiting can be useful, and 240 remaining unknowns show precisely where waiting is insufficient. All three policies receive failure classes in equal proportions; this deliberately adversarial distribution **is not a production failure-rate estimate**.

## Why the missing 120 matter

The fixture contains two equally sized, unkeyed, unobservable timeout classes: one committed, one never committed. Both look identical from the agent's side. The policy cannot safely distinguish them. Resend both and duplicate the former; refuse both and leave the latter missing. An operator needs trusted new evidence or a conscious risk decision. The experiment models this by refusing to infer completion from silence; it does not simulate the operator decision.

## What this does not establish

- Synthetic vendor, not a live payment or CRM integration. Receipt authenticity and settled absence are modeled capabilities.
- No concurrency, physical power failure, service compromise, transaction spanning the client and vendor, retention-window expiration, cancellation races, or multiple independent callers are tested.
- A fully idempotent tool implementation remains the preferred solution; the evidence rule addresses mixed-capability vendors.
- Duplicates are measured from vendor ground truth, not deduced from the local client DB. No exact-once delivery claim.

See `results.json` for the full machine-readable output. Next: add connector capability negotiation, fault classes for eventually consistent observations and idempotency expiry, and independent tests against a mock HTTP boundary before a real integration.
