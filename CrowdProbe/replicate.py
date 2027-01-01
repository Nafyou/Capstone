"""Fixed-policy replication: 32 new scenario seeds in the original dynamics.

This driver imports the actual discovery-study code; no parameter retuning.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from statistics import mean, stdev

import crowdprobe as cp

SEED_IDS = range(1000, 1032)
POOL_SIZE = 192
BUDGET = 24


def run(seed_ids=SEED_IDS):
    seed_ids = list(seed_ids)
    if len(seed_ids) < 2 or len(set(seed_ids)) != len(seed_ids):
        raise ValueError("replication requires at least two distinct seeds")
    trials = []
    for seed in seed_ids:
        points = cp.pool(seed, POOL_SIZE)

        def evaluate(index):
            return cp.simulate(cp.Scene.from_unit(points[index]))

        trials.append({
            p: cp.metrics(cp.search(points, p, BUDGET, evaluate, seed))
            for p in cp.POLICIES
        })
    averages = {
        p: {k: round(mean(row[p][k] for row in trials), 5)
            for k in trials[0][p] if k != "query_order"}
        for p in cp.POLICIES
    }
    paired = {}
    for baseline in ("uniform", "fixed", "physics"):
        ds = [row["adaptive"]["contacts"] - row[baseline]["contacts"] for row in trials]
        paired[baseline] = dict(
            mean_delta=round(mean(ds), 5), sd_delta=round(stdev(ds), 5),
            wins=sum(d > 0 for d in ds), ties=ds.count(0), losses=sum(d < 0 for d in ds),
        )
    return dict(
        simulator_sha256=hashlib.sha256(Path(cp.__file__).read_bytes()).hexdigest(),
        seed_ids=seed_ids, pool_size=POOL_SIZE, budget=BUDGET,
        means=averages, adaptive_minus_baseline_contacts=paired, trials=trials,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("replication.json"))
    args = parser.parse_args()
    report = run()
    args.output.write_text(json.dumps(report, separators=(",", ":"))+"\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "trials"}, indent=2))
