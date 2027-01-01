"""Offline swept-disc checks for synchronized planar trajectories."""
import argparse
import csv
import json
import math
from itertools import combinations
from pathlib import Path
import re

HEADER = ["time_s", "agent", "x_m", "y_m", "radius_m"]
EPS = 1e-9  # m; snap near-tangencies to contact


def load(stream):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise ValueError("expected header: " + ",".join(HEADER))
    frames, radii = [], {}
    for row in rows:
        if len(row) != 5 or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", row[1]):
            raise ValueError(f"line {rows.line_num}: invalid row or identifier")
        name = row[1]
        t, x, y, r = map(float, [row[0], *row[2:]])
        if not (0 <= t <= 1e8 and abs(x) <= 1e5 and abs(y) <= 1e5 and 0 < r <= 1e4):
            raise ValueError(f"line {rows.line_num}: out of range or nonfinite")
        if frames and t < frames[-1][0]:
            raise ValueError("timestamps must be sorted")
        if not frames or t != frames[-1][0]:
            frames.append((t, {}))
        if name in frames[-1][1]:
            raise ValueError(f"duplicate {name} at {t}")
        if radii.setdefault(name, r) != r:
            raise ValueError(f"radius changed for {name}")
        frames[-1][1][name] = (x, y)
    if len(frames) < 2 or len(radii) < 2:
        raise ValueError("need at least two frames and two agents")
    for t, pos in frames:
        if pos.keys() != radii.keys():
            raise ValueError(f"incomplete frame at {t}")
    return frames, radii


def sweep(p, q, radius, margin):
    """Relative positions p,q; return min gap, time fraction, contact interval or None."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    length = math.hypot(dx, dy)
    threshold = radius + margin
    if length == 0:
        gap = math.hypot(*p) - radius
        return gap, 0., (0., 1.) if gap <= margin + EPS else None
    ux, uy = dx / length, dy / length
    center = -(p[0] * ux + p[1] * uy)
    u = max(0., min(1., center / length))
    gap = math.hypot(p[0] + u * dx, p[1] + u * dy) - radius
    if gap > margin + EPS:
        return gap, u, None
    perpendicular = abs(p[0] * uy - p[1] * ux)
    half = math.sqrt(max(0., (threshold - perpendicular) * (threshold + perpendicular)))
    start = 0. if math.hypot(*p) <= threshold + EPS else min(u, (center - half) / length)
    end = 1. if math.hypot(*q) <= threshold + EPS else max(u, (center + half) / length)
    return gap, u, (max(0., start), min(1., end))


def evaluate(frames, radii, margin=0.):
    if not 0 <= margin <= 1e4:
        raise ValueError("margin must be between 0 and 10000 metres")
    pairs = []
    for a, b in combinations(sorted(radii), 2):
        relative = [(t, (pos[a][0] - pos[b][0], pos[a][1] - pos[b][1]))
                    for t, pos in frames]
        radius = radii[a] + radii[b]
        sampled = min(math.hypot(*p) - radius for _, p in relative)
        best, events = math.inf, []
        active = False
        for (t, p), (s, q) in zip(relative, relative[1:]):
            gap, u, window = sweep(p, q, radius, margin)
            when = t + u * (s - t)
            if gap < best:
                best, closest = gap, when
            if window is None:
                active = False
                continue
            lo, hi = window
            if not active or lo != 0:
                events.append(dict(start_s=t + lo * (s - t), hidden=True,
                                   gap_m=gap, closest_s=when))
            event = events[-1]
            event["end_s"] = t + hi * (s - t)
            if lo == 0 or hi == 1:
                event["hidden"] = False
            if gap < event["gap_m"]:
                event.update(gap_m=gap, closest_s=when)
            active = hi == 1
        pairs.append(dict(agents=[a, b], sampled_m=sampled, gap_m=best,
                          closest_s=closest, episodes=events))
    pairs.sort(key=lambda p: p["gap_m"])
    episodes = [e for p in pairs for e in p["episodes"]]
    return dict(frames=len(frames), agents=len(radii), margin_m=margin,
                max_step_s=max(b[0] - a[0] for a, b in zip(frames, frames[1:])),
                total=len(episodes), hidden=sum(e["hidden"] for e in episodes), pairs=pairs)


def render(frames, radii, report):
    template = Path(__file__).with_name("index.html").read_text(encoding="utf8")
    start = '<script type="application/json" id="data">'
    prefix, rest = template.split(start, 1)
    suffix = rest.split("</script>", 1)[1]
    payload = dict(frames=frames, radii=radii, report=report)
    data = json.dumps(payload, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return prefix + start + data + "</script>" + suffix


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", type=Path)
    ap.add_argument("--margin", type=float, default=0., help="extra clearance in metres")
    ap.add_argument("--html", type=Path, help="write a new offline replay file")
    ap.add_argument("--fail-on", choices=["hidden", "any"], help="exit 1 on matching episodes")
    args = ap.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig", newline="") as src:
            frames, radii = load(src)
        report = evaluate(frames, radii, args.margin)
        if args.html:
            page = render(frames, radii, report)
            with args.html.open("x", encoding="utf8") as dst:
                dst.write(page)
    except (ValueError, OSError, csv.Error) as exc:
        ap.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(bool(args.fail_on and report["hidden" if args.fail_on == "hidden" else "total"]))


if __name__ == "__main__":
    raise SystemExit(main())
