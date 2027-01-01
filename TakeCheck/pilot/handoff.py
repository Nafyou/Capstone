"""Pair TakeCheck browser exports with the exact windows they reviewed."""
import argparse
import hashlib
import json
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON field")
    return obj


def load(path):
    raw = path.read_bytes()
    obj = json.loads(raw, object_pairs_hook=unique)
    require(isinstance(obj, dict), f"{path.name}: expected an object")
    return obj, hashlib.sha256(raw).hexdigest()


def key(row):
    require(isinstance(row, dict), "invalid segment")
    episode = row.get("episode")
    require(type(episode) in (str, int) and 0 < len(str(episode)) <= 100,
            "invalid or truncated episode")
    a, b, c = (row.get(k) for k in ("start", "frame", "end"))
    require(all(type(i) is int for i in (a, b, c)) and 0 <= a <= b <= c < 2**53,
            "invalid frame bounds")
    return str(episode), a, b, c


def packet(queue_path, exports):
    report, digest = load(queue_path)
    source, synthetic = report.get("source"), report.get("synthetic")
    require(isinstance(source, str) and 0 < len(source) <= 200 and type(synthetic) is bool,
            "invalid or truncated source metadata")
    queue = report.get("queue")
    require(isinstance(queue, list) and 0 < len(queue) <= 500, "expected 1–500 windows")
    windows = {}
    for row in queue:
        k = key(row)
        require(k not in windows, "duplicate queue window")
        require(row.get("kind") in ("control", "flag"), "unknown window type")
        windows[k] = {"episode": k[0], "start": k[1], "frame": k[2], "end": k[3],
                      "kind": row["kind"], "votes": []}

    stale, issues, files = [], [], []
    for file_id, path in enumerate(exports, 1):
        data, fingerprint = load(path)
        files.append({"file": file_id, "sha256": fingerprint})
        votes = data.get("decisions")
        require(data.get("format") == "takecheck-review-v1" and isinstance(votes, list),
                f"export {file_id}: not a TakeCheck review")
        mismatched = data.get("source") != source or data.get("synthetic") is not synthetic
        if mismatched:
            issues.append(f"export {file_id}: source or synthetic marker differs")
        seen = set()
        for index, vote in enumerate(votes, 1):
            k = key(vote)
            choice = vote.get("decision")
            require(choice in ("keep", "inspect", "review"), "unknown decision")
            record = {"file": file_id, "row": index, "decision": choice}
            if mismatched or k not in windows:
                stale.append(dict(record, episode=k[0], start=k[1], frame=k[2], end=k[3],
                                  reason="source mismatch" if mismatched else "unknown window"))
                continue
            windows[k]["votes"].append(record)
            seen.add(k)
        n = data.get("unreviewed")
        if not mismatched and (type(n) is not int or n != len(queue) - len(seen)):
            issues.append(f"export {file_id}: unreviewed count disagrees with matched windows")

    counts = {}
    for item in windows.values():
        choices = [vote["decision"] for vote in item["votes"]]
        if not choices:
            status = "missing"
        elif len(set(choices)) > 1:
            status = "conflict"
        elif len(choices) > 1:
            status = "repeated"
        else:
            status = choices[0]
        item["status"] = status
        counts[status] = counts.get(status, 0) + 1
    todo = len(queue) - counts.get("keep", 0)
    return {"format": "takecheck-handoff-v1", "synthetic": synthetic,
            "queue_sha256": digest, "exports": files,
            "summary": {"windows": len(queue), "needs_attention": todo,
                        "stale_votes": len(stale), "counts": counts},
            "next": "reconcile" if todo or issues or stale else "human sign-off",
            "issues": issues, "stale": stale, "windows": list(windows.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    parser.add_argument("exports", nargs="+", type=Path)
    parser.add_argument("-o", "--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = packet(args.queue, args.exports)
        with args.output.open("x", encoding="utf8") as dest:
            json.dump(result, dest, indent=2)
            dest.write("\n")
    except (ValueError, OSError) as error:
        parser.error(str(error))
    summary = result["summary"]
    print(f"{summary['needs_attention']}/{summary['windows']} windows need attention; "
          f"{summary['stale_votes']} stale votes; {len(result['issues'])} file issues. "
          f"Next: {result['next']}.")
    return int(result["next"] == "reconcile")


if __name__ == "__main__":
    raise SystemExit(main())
