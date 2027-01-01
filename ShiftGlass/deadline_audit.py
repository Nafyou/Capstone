#!/usr/bin/env python3
"""Read-only MoRoOp kit supply deadline audit. No per-job records emitted."""
import argparse
import json
from pathlib import Path
from statistics import median

COLS = ["payload", "outcome", "start_time", "due_date", "finish_time", "release_date"]
SUCCEED, FAIL = "SUCCESS", "FAILURE"

def summarize(rows):
    jobs = []
    excluded, unknown_type = 0, 0
    for row in rows:
        try:
            kind = json.loads(row["payload"]).get("job_type")
        except (TypeError, ValueError, AttributeError, KeyError):
            kind = None
        if not kind:
            unknown_type += 1
        elif kind != "kit supply":
            excluded += 1
        else:
            jobs.append(row)
    stat = dict(all_rows=len(rows), non_kit=excluded, unknown_job_type=unknown_type,
                kit_jobs=len(jobs), success=0, failure=0, unknown_outcome=0,
                missing_due=0, missing_finish=0, missing_start=0, missing_release=0,
                success_missing_due_or_finish=0, deadline_evaluable_success=0,
                on_time_success=0, late_success=0,
                start_due_evaluable=0, already_late_at_start=0,
                late_success_start_due_evaluable=0, late_success_already_late_at_start=0)
    late_sec=[]
    timings={g:{k:[] for k in ("release_to_start","start_to_finish")} for g in ("on_time_success","late_success")}
    for row in jobs:
        outcome=row.get("outcome")
        due,finish,start=(row.get(x) for x in ("due_date","finish_time","start_time"))
        stat["missing_due"] += due is None
        stat["missing_finish"] += finish is None
        stat["missing_start"] += start is None
        release=row.get("release_date")
        stat["missing_release"] += release is None
        known_start=due is not None and start is not None
        late_start=known_start and start > due
        stat["start_due_evaluable"] += known_start
        stat["already_late_at_start"] += late_start
        if outcome==FAIL:
            stat["failure"]+=1
        elif outcome==SUCCEED:
            stat["success"]+=1
            if due is None or finish is None:
                stat["success_missing_due_or_finish"]+=1
                continue
            stat["deadline_evaluable_success"]+=1
            delta=(finish-due).total_seconds()
            group="on_time_success" if delta<=0 else "late_success"
            if start is not None:
                if release is not None:
                    timings[group]["release_to_start"].append((start-release).total_seconds())
                timings[group]["start_to_finish"].append((finish-start).total_seconds())
            if delta<=0:
                stat["on_time_success"]+=1
            else:
                stat["late_success"]+=1
                late_sec.append(delta)
                stat["late_success_start_due_evaluable"]+=known_start
                stat["late_success_already_late_at_start"]+=late_start
        else:
            stat["unknown_outcome"]+=1
    stat["median_lateness_s_late_success"]=median(late_sec) if late_sec else None
    for group, measures in timings.items():
        for label, values in measures.items():
            stat[group+"_"+label+"_n"]=len(values)
            stat[group+"_"+label+"_median_s"]=median(values) if values else None
    # All kit jobs remain in the denominator for confirmed success and on-time success.
    # An unknown does not become an observed failure.
    stat["confirmed_success_rate"]=stat["success"]/len(jobs) if jobs else None
    stat["confirmed_on_time_success_rate"]=stat["on_time_success"]/len(jobs) if jobs else None
    return stat

def run(directory):
    import pyarrow.parquet as pq
    files=sorted(directory.rglob("*_jobs.parquet"))
    if not files:
        raise ValueError("No *_jobs.parquet files found")
    report={}
    combined=[]
    for f in files:
        shift=f.name.removesuffix("_jobs.parquet")
        if shift in report:
            raise ValueError(f"Duplicate shift file: {shift}")
        rows=pq.read_table(f,columns=COLS).to_pylist()
        report[shift]=summarize(rows)
        combined.extend(rows)
    return {"shifts":report,"total":summarize(combined)}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,help="Directory with downloaded MoRoOp jobs Parquet files")
    args=parser.parse_args()
    try:
        print(json.dumps(run(args.directory),indent=2,allow_nan=False))
    except (ValueError,OSError,ImportError) as e:
        parser.exit(1,f"{e}\n")

if __name__=="__main__":
    main()
