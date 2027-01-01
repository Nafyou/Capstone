"""Reference scorer for ordered, offline manipulation attempts."""
import json
import re
import sys

BURST = re.compile(rb"F+")


def score(trace: bytes) -> dict[str, int]:
    successes = trace.count(b"S")
    assists = trace.count(b"H")
    if not trace or successes + assists + trace.count(b"F") != len(trace):
        raise ValueError("expected a nonempty sequence of S, F or H")
    bursts = longest = unresolved = 0
    for run in BURST.finditer(trace):
        bursts += 1
        length = run.end() - run.start()
        longest = max(longest, length)
        if run.end() == len(trace):
            unresolved = length
    return {
        "attempts": len(trace),
        "autonomous": successes,
        "assists": assists,
        "bursts": bursts,
        "recovered": trace.count(b"FS"),
        "longest": longest,
        "unresolved": unresolved,
    }


def main() -> int:
    for number, raw in enumerate(sys.stdin.buffer, start=1):
        trace = raw.removesuffix(b"\n").removesuffix(b"\r")
        if trace:
            try:
                print(json.dumps(score(trace), separators=(",", ":")))
            except ValueError as error:
                print(f"Line {number}: {error}", file=sys.stderr)
                return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
