"""Bake three one-variable interventions into the offline player."""
from dataclasses import asdict
import json
from pathlib import Path
from crowdprobe import Scene, simulate

ROOT = Path(__file__).resolve().parent


def cases():
    for visibility in (0.35, 1.0, 2.6):
        scene = Scene(-0.8, 0, visibility, 1.1, 1.4)
        trace = []
        result = simulate(scene, trace)
        yield dict(scene=asdict(scene), result=asdict(result), trace=trace)


if __name__ == "__main__":
    page = (ROOT / "player.html.in").read_text(encoding="utf-8")
    data = json.dumps(list(cases()), separators=(",", ":"))
    (ROOT / "replay.html").write_text(page.replace("/*CASES*/", data), encoding="utf-8")
