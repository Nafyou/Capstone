"""Explore one late ticket receipt, two viewers and a handoff. No external I/O."""
import argparse
import itertools
import json

POLICIES = ("at_join", "at_fanout", "cancel_group", "interlock")
EVENTS = "RVABD"
EXAMPLE = "RVABD"


def orders():
    # Reply precedes both delivery attempts and its duplicate. V is unconstrained.
    for p in itertools.permutations(EVENTS):
        if all(p.index("R") < p.index(c) for c in "ABD"):
            yield "".join(p)


def run(order, policy):
    if order not in orders() or policy not in POLICIES:
        raise ValueError("Expected a valid order and policy")
    active = set("AB")
    audience = set(active)
    committed = False
    delivered = set()
    trace = []
    for event in order:
        if event == "R":
            committed = True  # model one durable record, distinct from notification
            if policy == "at_fanout":
                audience = set(active)
            note = "Ticket 42 confirmed; one receipt recorded, notifications queued."
        elif event == "D":
            note = "Duplicate receipt ignored." if committed else "Recorded late evidence."
            committed = True
        elif event == "V":
            active.remove("A")
            if policy == "cancel_group":
                audience.clear()
            note = "A leaves the case. B stays assigned."
        else:
            allowed = event in (active if policy == "interlock" else audience)
            if allowed:
                delivered.add(event)
            note = event + (": receipt shown." if allowed else ": receipt withheld.")
        trace.append(event + " | " + note)
    # Independent oracle from event order, not the implementation's active set.
    expected = {"B"}
    if order.index("A") < order.index("V"):
        expected.add("A")
    return dict(order=order, policy=policy, leaked=sorted(delivered - expected),
                missed=sorted(expected - delivered), confirmed=committed, trace=trace)


def benchmark():
    report = {}
    for policy in POLICIES:
        rows = [run(o, policy) for o in orders()]
        report[policy] = dict(schedules=len(rows), leaks=sum(bool(r["leaked"]) for r in rows),
                              missed=sum(bool(r["missed"]) for r in rows),
                              unconfirmed=sum(not r["confirmed"] for r in rows),
                              failures=[r["order"] for r in rows if r["leaked"] or r["missed"]])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", choices=list(orders()), default=EXAMPLE)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = benchmark()
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print("One ticket already created. Reply lost. A and B share one receipt lookup.")
    for policy, scores in report.items():
        print(f"\n{policy} | {scores['schedules']} orders: {scores['leaks']} leaks, {scores['missed']} missed")
        row = run(args.trace, policy)
        print(*row["trace"], sep="\n")
        print("Leaked:", row["leaked"], "Missed:", row["missed"])


if __name__ == "__main__":
    main()
