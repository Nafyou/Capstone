# The missing receipt | Design decisions

> “I need the robot kits for Monday. I only have the budget for one class set.”

A fictional teaching case. The first version introduced three infrastructure names before the visitor got to make a decision. The redesign starts at checkout. One frozen screen can mean either **one order** or **no order**. A useful interface must explain both, without pretending that the assistant can see the answer.

## Design review

**1. What problem should disappear?** A teacher should be able to decide whether to try again without understanding idempotency, queues or database commits.

**2. What works today?** In an ordinary order workflow a person may check a receipt, inspect order history, then ask support to look it up. A negative search can still mean the write is pending. [Stripe’s error guidance](https://docs.stripe.com/error-low-level) illustrates the engineering side of the ambiguity; the fictional store here deliberately has no duplicate prevention. The strong alternative is a store that supports a stable retry key, not a prettier spinner.

A credible alternative is an existing ticket tool. [Gorgias](https://docs.gorgias.com/en-US/review-customer-history-in-gorgias-2390890) already shows Shopify orders alongside ticket history and [logs assignment changes](https://docs.gorgias.com/en-US/other-ticket-management-features-81836). The real question is whether a person with identical information can reach a correct decision faster.

**3. What changes?** Let the person take an action, then turn the same receipt into two possible outcomes. One illustrated kit becomes two when the first order actually succeeded and a retry creates another. The two-outcome view is for teaching; it does not imply a live assistant knows either history. Give unresolved cases an owner, and distinguish the first timeout from later evidence.

**4. Who benefits?** The buyer avoids a second charge; purchasing knows what to investigate; an engineer can open the experiment data without turning the first screen into an incident report. Target: four of five first-time readers explain why no receipt is not proof of failure and identify who should act next.

**5. What could go wrong?** Two histories might look like two actual orders. People may assume a check always gives a final answer. Include a no-answer case and contrast it with a source that can rule out a late order. Keep the simulation label visible and never send a request to a vendor.

**6. Cost.** Static HTML, an original local SVG, CSS and JavaScript. No remote fonts, purchased animation package, model calls or external checkout. Usability test estimate: five 10-minute sessions and one hour for review. Hosting and participant compensation are separate.

**7. Time.** One iteration for layout and copy, one for browser testing and corrections. A separate moderated test is still needed.

**8. What counts?** Midpoint: on a 375 px layout the first decision is visible without scrolling. Final: a reader can try again, check the alternative, hand over an unresolved case and receive later evidence on the correct shift. For a separate operational trial, give operators the exact same evidence at the same time in a ticket timeline, a one-page checklist and the replay. On 20 de-identified cases target 30% less median decision time without additional wrong releases, duplicate orders or misses. Include wait and escalation time separately. No advantage is established yet. Compare against the prior version with first-time readers, counterbalance prototype order and record first choice, time, explanation, and any request for help. Browser checks do not establish user outcomes.

## Reference shelf

- [Rerun](https://rerun.io/docs/viewer/ui/selection): keep an incident’s evidence, access and safe next step aligned to one point in time.

- [21ar/open-ui](https://github.com/21ar/open-ui): make the state change itself the explanation. The object that changed should be the object you see.
- [Affect UI](https://github.com/flohoeller/affectui): put handoffs and authorization decisions where a person can inspect them.
- [React Bits](https://github.com/DavidHDev/react-bits): use motion briefly, in response to an action. Respect reduced motion.
- [shadcn/ui](https://github.com/shadcn-ui/ui): simple, familiar controls with keyboard focus and explicit state.
- [Impeccable](https://github.com/pbakaus/impeccable): critique hierarchy and typography on the actual page, including narrow screens.

Selection context: [UI components, Dec 25–31](https://gittrend.io/trending/ui-components?time=week), [design systems, Dec 25–31](https://gittrend.io/trending/design-system?time=week), [December archive](https://starpace.dev/monthly/2026-12/ui). These trackers group libraries, tools and end-user products differently. Popularity guided discovery, not evidence that a particular style works. These are design references, not dependencies.
