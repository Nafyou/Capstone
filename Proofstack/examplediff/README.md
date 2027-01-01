# ExampleDiff | When the example still validates but the meaning changes

A fictional preview endpoint, two tiny OpenAPI 3.1 fixtures, no network or dependencies. Independent concept project for developer-documentation and API-tooling teams. Not a claim that Fern, Postman or any provider has this bug.

## Reproduce
Node 24.24.0 tested. Built-in TypeScript execution (type annotations stripped; no tsc check).

    node lab.ts
    node --test lab.test.ts

Open report.html for the one-screen review card. It is a static illustration of the fixture output, not a live generated page. The CLI reads before.json and after.json.

## Three connected demonstrations

1. Reproduce semantic drift. Both versions show limit=0 in an unchanged integer/nonnegative schema. A small independent fixture response changes from [] to five records because the explicitly selected simulated policy changed. The subset validator accepts both. This is not a general OpenAPI validator.
2. Review the changed assumption alongside the example. The review card displays the two descriptions and an independently authored expectation table with four checks. Exactly one old-contract expectation is violated: zero now returns five, not none. Positive limits behave as before. The changed description suggests where to investigate; it does not establish server behavior. The simulator implements chosen policy, not natural-language inference.
3. Agent decision check. A proposed zero-limit operation under a cap of 2 cannot proceed if the policy is unknown or means all records. Under the confirmed empty-list semantics, zero may proceed. An explicit bounded request of 2 passes either policy. These are simulated preflight decisions on one parameter, not a production security boundary. A separate spec or policy artifact supplied by an authorized API owner should be used rather than making the generated example its own oracle.

## Counterexample
Someone may intentionally want unlimited preview items. If a human explicitly permits it, the registered policy allows it, and the fixture total does not exceed the known cap, the guard accepts. Simply blocking all zero values is wrong. In a real system, the total may not be known or stable; use enforced server-side limits, not an assumed preflight count.

## What next?
The credible hypothesis is faster diagnosis of semantic regressions in docs and tool calls. Compare the review card against code/spec review and existing contract test infrastructure using real consented API changes. Measure time and missed/regression false positives, not merely how many schema rules passed. One hand-authored fixture, seven local tests, no external server, no actual Fern/Postman integration, no production claim. For genuine product evaluation, acquire authorized examples, versioned owner-approved invariants, and independent response evidence.
