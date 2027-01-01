# Should we ask the client for another page?

Imagine a client has five minutes before a meeting. Their tax specialist knows this year’s qualified research expenses and has one prior workpaper that confirms **zero**. Two years are still missing. Can the specialist preview the calculation now? Yes. Can they close the file? No.

### 1. What’s the problem?

The client wants a quick estimate. The specialist needs a defensible file. Those decisions don’t always need the same evidence.

### 2. How does it work today?

[Onshore](https://onshore.com/) already connects records, applies AI and has a credentialed professional verify the figures. [TaxDome](https://taxdome.com/secure-messages) already lets clients scan documents and answer requests. A good spreadsheet can flag blanks and implement the same formula.

We don’t know how Onshore handles this case. Ask a tax specialist: **“Walk me through the last file you reopened. Which document changed your estimate, and which did you need only to finish the file?”** Then ask the client what it took to find that document.

### 3. What’s different?

Separate the first useful answer from final review. For this 2025 example, one confirmed prior zero and $240,000 of current qualified expenses determine a **$14,400 preview**. A blank never qualifies as that zero. Folio still requires all four years before final review. That last control is a product choice, not an IRS instruction. See the [rule and limits](RULES.md).

Try the shortcut on records **already available**. If the client needs to dig through files, ask for the remaining records together. Better software should know when to stop calculating *and* when to stop interrupting.

### 4. Who benefits, and by how much?

Consider 64 equally weighted synthetic histories: each of three prior years independently takes $0, $120k, $180k or $240k. Current expenses are fixed at $240k. Count only the evidence needed for a preview, not completion.

| Policy | Prior-year amounts requested | Client reply rounds if each request gets one complete reply |
|---|---:|---:|
| One batch of three per case | 192 | 64 |
| One at a time until zero or all three | 148 | 148 |
| One request: show one known zero or send all three | 118 | 64 |

With sequential requests, 16 histories stop at one, 12 at two and 36 at three. That’s **44 fewer amounts but 84 more rounds** if every lookup goes back to a person.

The last row is a best case. In 37 histories, someone already knows which page proves zero. In the other 27, they send all three. That’s 37 + 81 = **118**. If someone must search every file to answer, we may just be moving work onto the client. All three policies still need 192 prior-year amounts for complete review. See the [experiment](RESULTS.md).

These counts are not evidence of faster work, client savings or the real prevalence of zeroes.

A credit practice might pay for less reviewer rework. Ask for a paid pilot only if the practice can see fewer minutes per correct decision without more client interruptions.

### 5. What could sink it?

A prior $0 credit is not proof of $0 qualified expenses. A photo may show the wrong entity, year or field. If specialists cannot share provisional numbers or have all records immediately, the preview may have little value. If a client texts an image, a refusal cannot undo delivery to the carrier.

### 6. What would a test cost?

Assume one engineer for 16 hours at $75/hour and three reviewers for two hours each at $150/hour. **$2,100** in labor. Existing phones and laptops, synthetic records, simulated inbox. No recurring carrier or hosting spend for this local test. Production messaging, legal review, independent security testing, storage and support require separate estimates.

### 7. How long?

Five working days once reviewers are available. Two days to agree on cases and correct decisions, one to rehearse, two to measure and adjudicate. This is a test schedule, not a launch date.

### 8. What would count as success?

**Midpoint:** reviewers must distinguish missing, confirmed zero and positive amounts, catch a wrong-year source and reopen a changed case. Stop if a stale approval can pass as current inside the app.

**Final:** give each reviewer 12 matched pairs of synthetic cases. Randomize which version gets Folio versus a spreadsheet with source links, formulas and blank checks. Counterbalance tool order. Measure time to correct preview and complete review separately. Count client contacts. Ask a second reviewer to locate the decisive source.

Advance only with **zero unsupported approvals**, no drop in correct decisions, no extra client contacts, at least **25% lower median time to a correct preview** and no slower median final review. Report individual results and unresolved cases. These are proposed thresholds. Three reviewers cannot establish market-wide superiority.

## Integration plan · proposed, not deployed

[Onshore’s engineering role](https://careers.kula.ai/onshore/70662-software-engineer-ii) calls for React, TypeScript, SST and LLM workflows. Start with a read-only trial alongside the team’s existing process.

1. **Evidence.** Give the React view a TypeScript record per year: missing, proposed or confirmed. Preserve the page, location, source version and reviewer. Display the crop beside the amount. Keep previous decisions as history, never current approval after a correction.
2. **Intake.** Text a generic sign-in link, never a document or access credential. After authentication and case authorization, place uploads in a private [bucket](https://sst.dev/docs/component/aws/bucket/). Use a [queue](https://sst.dev/docs/component/aws/queue/) and [worker](https://sst.dev/docs/component/aws/function/) for validated, deduplicated page processing.
3. **Suggestion.** On approved data only, compare local extraction to an LLM that proposes typed fields and evidence spans. Require an exact source match. Abstain on conflicting pages or uncertain years. A model cannot infer zero, decide qualification, calculate, approve or contact clients.
4. **Decision.** Recompute on the server. Use [conditional writes](https://sst.dev/docs/component/aws/dynamo/) against the reviewed evidence version. A late result cannot replace a human correction. Replay duplicates, out-of-order updates and cross-client access attempts before a pilot.
5. **Launch gate.** Before real intake, review tax-data use and disclosure, client consent, provider contracts, access controls, encryption, retention, deletion, recovery and incident response. See [IRS Publication 4557](https://www.irs.gov/pub/irs-pdf/p4557.pdf) and [FTC Safeguards Rule guidance](https://www.ftc.gov/business-guidance/resources/ftc-safeguards-rule-what-your-business-needs-know). No compliance or security certification is claimed.

## A quieter client experience · design hypothesis

1. **Problem.** The client wants to hand over the right document and get on with the day, not learn tax law.
2. **Today.** Clients use email, portals and document checklists. Our first Folio demo opened directly on the specialist’s calculation.
3. **Change.** Show what’s already here, the one missing document and a clear handoff. Keep calculations, uncertainty and approval in the specialist’s view.
4. **Who cares?** Clients who aren’t tax specialists and preparers who must untangle misunderstandings. Less hesitation and fewer incomplete submissions would help both.
5. **Risk.** A reassuring screen could accidentally imply the return is complete. A received photo is not a verified amount.
6. **Cost.** Budget four engineering hours at $75/hour and six volunteers at $30 each for a synthetic usability session: $480.
7. **Time.** Two working days for recruitment, paired sessions and fixes.
8. **Test.** Halfway, check that participants distinguish “received” from “reviewed.” Then counterbalance the old and new demos across matched cases. Aim for all six clients to find the right upload action without prompting, at least 25% lower median task time, no unsupported approvals and no mistaken belief that a return was filed. Report actual results separately; none are available yet.
