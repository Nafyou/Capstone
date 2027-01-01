"""Check both entry points and optionally time equivalent CLI workloads."""
import argparse
import itertools
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
PYTHON = [sys.executable, str(HERE / "trace_score.py")]


def run(command, payload):
    result = subprocess.run(command, input=payload, stdout=subprocess.PIPE, check=True)
    return [json.loads(record) for record in result.stdout.splitlines()]


def compare(expected, actual, cases):
    if len(actual) != len(expected):
        raise AssertionError(f"expected {len(expected)} records, received {len(actual)}")
    for i, (left, right) in enumerate(zip(expected, actual)):
        if left != right:
            raise AssertionError(f"case {i}, {cases[i][:40]!r}: {left} != {right}")


def verify(command):
    # Hand-checked expectations for the example, independent of either scorer.
    examples = (HERE / "example.txt").read_bytes().splitlines()
    keys = "attempts autonomous assists bursts recovered longest unresolved".split()
    expected = [dict(zip(keys, values)) for values in (
        (12, 9, 0, 3, 3, 1, 0),
        (12, 9, 0, 1, 0, 3, 3),
        (12, 8, 1, 2, 1, 2, 0),
    )]
    compare(expected, run(command, b"\r\n\r\n".join(examples)), examples)
    compare([], run(command, b"\n"), [])
    for invalid in (b"SF?S", b"S H", b"s", b"S\x00", b"\xff"):
        result = subprocess.run(command, input=invalid, capture_output=True)
        if result.returncode != 1 or result.stdout:
            raise AssertionError(f"invalid input not cleanly rejected: {invalid!r}")


def measure(command, data, repeats):
    trial = run(command, data)  # warm up before timing
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = run(command, data)
        samples.append(time.perf_counter() - start)
        compare(trial, result, data.splitlines())
    return trial, statistics.median(samples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", type=Path, help="compiled Blood executable")
    parser.add_argument("--bench", action="store_true", help="also time 4M synthetic events")
    args = parser.parse_args()
    if args.bench and not args.native:
        parser.error("--bench requires --native")
    verify(PYTHON)
    if not args.native:
        print("Python examples and invalid-input checks passed. Native parity NOT run.")
        return
    native = [str(args.native.resolve())]
    verify(native)
    cases = [bytes(events) for n in range(1, 9)
             for events in itertools.product(b"FSH", repeat=n)]
    cases.extend([b"F" * 100_000, b"SFH" * 65_536, b"F" * 65_536 + b"S"])
    data = b"\n".join(cases) + b"\n"
    compare(run(PYTHON, data), run(native, data), cases)
    print(f"Both CLIs passed examples, invalid input and {len(cases):,} parity cases.")
    if args.bench:
        # Fixed synthetic workload; each session has exactly 40,000 attempts.
        rows = [b"SSFFSSSFHS" * 4000] * 100
        data = b"\n".join(rows) + b"\n"
        reference, py_time = measure(PYTHON, data, 5)
        candidate, native_time = measure(native, data, 5)
        compare(reference, candidate, rows)
        print("4,000,000 attempts, median of 5 CLI runs, including startup, pipes and JSON:")
        print(f"Python {py_time:.4f}s; Blood {native_time:.4f}s")


if __name__ == "__main__":
    main()
