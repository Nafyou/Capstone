"""CrowdProbe: self-contained crossing counterexamples for social navigation."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from math import dist, hypot
from pathlib import Path
from random import Random
from statistics import mean, stdev

DT, GOAL, CRUISE = 0.1, 9.0, 1.2
RADII = 0.32 + 0.28
POLICIES = ("uniform", "fixed", "adaptive", "physics")
DEFAULTS = dict(seeds=32, pool_size=192, budget=24)


@dataclass(frozen=True)
class Scene:
    phase_a: float    # pedestrian arrival minus unimpeded robot arrival, seconds
    phase_b: float
    visibility: float  # distance from robot to crosswalk before pedestrian is visible, m
    speed: float      # pedestrian speed magnitude, m/s
    braking: float    # robot deceleration magnitude, m/s²

    def walkers(self):
        return ((3.0, self.phase_a, self.speed), (6.0, self.phase_b, -self.speed))

    @classmethod
    def from_unit(cls, u):
        a, b, v, s, d = u
        return cls(4*a-2, 4*b-2, 0.35+2.4*v, 0.7+1.1*s, 0.65+1.8*d)


@dataclass(frozen=True)
class Result:
    clearance: float
    closest_crossing: int
    elapsed: float
    reached: bool
    stops: int
    cruise_clearance: float

    @property
    def contact(self):
        return self.clearance <= 0

    @property
    def buffered_stop(self):
        # A diagnostic specific to these scripted, non-reactive walkers.
        return self.stops > 0 and self.cruise_clearance > 0


def separation(dx, dy, vx, vy, horizon):
    """Minimum edge gap along a linear relative-motion segment (metres)."""
    speed2 = vx*vx + vy*vy
    t = min(horizon, max(0.0, -(dx*vx + dy*vy)/speed2)) if speed2 else 0.0
    return hypot(dx+vx*t, dy+vy*t) - RADII


def simulate(scene, trace=None):
    """Score a deterministic run. A supplied list receives [t, robot x, A y, B y, v]."""
    walkers = scene.walkers()
    initial_y = [-vy*(cx/CRUISE+phase) for cx, phase, vy in walkers]
    cruise_clearance = min(
        separation(cx, y, -CRUISE, vy, GOAL/CRUISE)
        for (cx, _, vy), y in zip(walkers, initial_y)
    )
    x, v, gap, closest, stops = 0.0, CRUISE, float("inf"), 0, 0
    for step in range(201):
        t = step*DT
        ys = [y + t*w[2] for y, w in zip(initial_y, walkers)]
        if trace is not None:
            trace.append([round(z, 5) for z in (t, x, *ys, v)])
        if x >= GOAL or step == 200:
            break
        # A simple, deliberately imperfect controller: assume immediate cruise
        # when deciding whether the next 1.6 s of travel would be clear.
        brake = any(
            cx-x <= scene.visibility and separation(cx-x, y, -CRUISE, vy, 1.6) < 0.2
            for (cx, _, vy), y in zip(walkers, ys)
        )
        new_v = max(0.0, v-scene.braking*DT) if brake else min(CRUISE, v+DT)
        stops += int(v > 0 and round(new_v, 12) == 0)
        v = round(new_v, 12)
        for i, ((cx, _, vy), y) in enumerate(zip(walkers, ys), 1):
            edge = separation(cx-x, y, -v, vy, DT)
            if edge < gap:
                gap, closest = edge, i
        x = round(x + v*DT, 12)
    return Result(gap, closest, round(t, 3), x >= GOAL, stops, cruise_clearance)


def shortfall(point):
    """Parameter-only baseline: braking distance minus sight and timing margins."""
    s = Scene.from_unit(point)
    stopping = CRUISE**2 / (2 * s.braking)
    offset = min(abs(s.phase_a), abs(s.phase_b)) * s.speed
    return stopping + RADII - s.visibility - offset


def search(points, policy, budget, evaluate, seed):
    """All policies see parameters, but only get labels through a charged call."""
    if policy not in POLICIES or not 1 <= budget <= len(points):
        raise ValueError("unknown policy or infeasible budget")
    rng = Random(seed)
    remaining = dict(enumerate(points))
    nearest = dict.fromkeys(remaining, float("inf"))
    local_gap = {}
    observations = {}
    for step in range(budget):
        if policy == "uniform":
            index = rng.choice(list(remaining))
        elif policy == "physics":
            index = max(remaining, key=lambda i: shortfall(points[i]))
        elif not step:
            index = min(remaining, key=lambda i: dist(points[i], [0.5]*5))
        elif policy == "fixed" or step < 6 or step % 3 == 0:
            index = max(remaining, key=nearest.get)
        else:
            # Exploit observations near first contact, but discount distant neighbors.
            index = min(remaining, key=lambda i: abs(local_gap[i])/0.2 + nearest[i])
        point = remaining.pop(index)
        outcome = evaluate(index)
        observations[index] = outcome
        for i, candidate in remaining.items():
            distance = dist(point, candidate)
            if distance < nearest[i]:
                nearest[i] = distance
                local_gap[i] = outcome.clearance
    return observations


def pool(seed, size):
    rng = Random(f"scenarios:{seed}")
    return [tuple(rng.random() for _ in range(5)) for _ in range(size)]


def metrics(results):
    values = list(results.values())
    contacts = [i for i, r in enumerate(values, 1) if r.contact]
    return {
        "query_order": list(results),
        "contacts": len(contacts),
        "any_contact": int(bool(contacts)),
        "first_or_budget_plus_one": min(contacts, default=len(values)+1),
        "crossings_hit": len({r.closest_crossing for r in values if r.contact}),
        "buffered_stops": sum(r.buffered_stop for r in values),
        "min_gap_m": round(min(r.clearance for r in values), 5),
        "mean_delay_s": round(mean(r.elapsed - GOAL/CRUISE for r in values), 5),
        "timeouts": sum(not r.reached for r in values),
    }


def benchmark(seeds, pool_size, budget):
    if seeds < 2:
        raise ValueError("need at least two paired trials")
    trials = []
    for seed in range(seeds):
        points = pool(seed, pool_size)
        def evaluate(index):
            return simulate(Scene.from_unit(points[index]))

        trials.append({p: metrics(search(points, p, budget, evaluate, seed)) for p in POLICIES})
    averages = {
        p: {k: round(mean(row[p][k] for row in trials), 5) for k in trials[0][p] if k != "query_order"}
        for p in POLICIES
    }
    paired = {}
    for baseline in ("uniform", "fixed", "physics"):
        diffs = [row["adaptive"]["contacts"] - row[baseline]["contacts"] for row in trials]
        paired[baseline] = dict(
            mean_delta=round(mean(diffs), 5), sd_delta=round(stdev(diffs), 5),
            wins=sum(d > 0 for d in diffs), ties=diffs.count(0), losses=sum(d < 0 for d in diffs),
        )
    return dict(seeds=seeds, pool_size=pool_size, budget=budget,
                means=averages, adaptive_minus_baseline_contacts=paired, trials=trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name, default in DEFAULTS.items():
        parser.add_argument("--"+name.replace("_", "-"), type=int, default=default)
    parser.add_argument("--output", type=Path)
    args = vars(parser.parse_args())
    destination = args.pop("output")
    report = benchmark(**args)
    if destination:
        destination.write_text(json.dumps(report, separators=(",", ":"))+"\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "trials"}, indent=2))


if __name__ == "__main__":
    main()
