# Did it quote the right page?

A correct-looking $540,000 is **three years** of expenses in the practice extract. It cannot substitute for this year's $180,000. Even a correct citation from the wrong page version must wait.

Run `node --test test.mts` on Node 24. No network, dependencies, model call or real returns. The tests include the full input format. 19/19 passed locally. This is standalone TypeScript, separate from the browser, relay and native OCR.

1. Trusted code selects a synthetic document version, one-based page and expected tax year. Store the immutable job returned by `pin` **outside** the model conversation.
2. Supply the model with the digest, selected text and requested fields. Treat its entire parsed JSON response as untrusted. This exercise uses fixtures in place of the model.
3. Re-read the source from trusted storage and call `assess(current, job, parsedResponse)`. It checks page identity, revision, complete quoted row and recomputed cents; rejects additional fields and returns **hold** without an amount on mismatch. A match returns **review** only.

A digest binds a job to text; it does not authenticate the caller or prove the text matches an image. This narrow five-line synthetic grammar needs no model to parse it. It demonstrates how to challenge a proposed value, not that a model adds value. For a future pilot, compare model suggestions with deterministic extraction on blinded, independently labelled crops, track wrong suggestions and abstentions separately, and show the original image to a reviewer before any downstream use. Require authenticated access, strict request size limits, duplicate-key rejection before JSON parsing and transactional version checks on save. No eligibility or filing decision.
