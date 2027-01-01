"""Read-only review queue for LeRobot v3 recorded state/action vectors.
Flags are triage suggestions, not data quality labels or commands.
"""
import argparse
from bisect import bisect_left
from collections import defaultdict
import json
import math
import random
import statistics
from pathlib import Path

def norm(a,b):
    if not a or len(a)!=len(b) or not all(isinstance(x,(int,float)) and math.isfinite(x) for x in [*a,*b]):
        return None
    return math.sqrt(sum((x-y)**2 for x,y in zip(a,b))/len(a))

def fixture():
    """Known toy injection locations, not physical recordings."""
    rows=[]
    for ep in range(8):
        for frame in range(180):
            angle=math.sin(frame/12)*0.10
            # Two long low-motion anomalies, two transient corruptions; a rare valid high-motion take.
            action=[angle,0.2]
            state=[angle,0.2]
            if ep in (0,1) and 50<=frame<=100:
                state=[0.2,0.2]
                action=[0.4,0.2]
            if ep==2 and frame==75:
                action=[8,0.2]
            if ep==3 and frame==120:
                state=[7,0.2]
            if ep==4 and 70<=frame<=90:
                state=[angle*10,0.2]
                action=[angle*10,0.2]
            rows.append(dict(episode_index=ep,frame_index=frame,
                             timestamp=frame/30,action=action,**{"observation.state":state}))
    return rows,30

def load_dataset(path):
    import pyarrow.parquet as pq
    root=Path(path)
    info=json.loads((root/"meta/info.json").read_text())
    fps=float(info["fps"])
    if not math.isfinite(fps) or fps<=0:
        raise ValueError("Invalid dataset fps")
    paths=sorted((root/"data").rglob("*.parquet"))
    if not paths:
        raise ValueError("No local data parquet files found")
    rows=[]
    required={"episode_index","frame_index","timestamp"}
    for file in paths:
        p=pq.ParquetFile(file)
        cols=set(p.schema_arrow.names)
        if not required<=cols:
            raise ValueError(f"Missing columns {required-cols} in {file}")
        available=sorted(cols & (required|{"observation.state","action"}))
        for batch in p.iter_batches(columns=available,batch_size=2048):
            rows.extend(batch.to_pylist())
    return rows,fps

def features(rows,fps):
    ordered=sorted(rows,key=lambda x:(x["episode_index"],x["frame_index"]))
    prev=None
    seen=set()
    result=[]
    for row in ordered:
        ep=int(row["episode_index"])
        fr=int(row["frame_index"])
        key=ep,fr
        if key in seen:
            raise ValueError(f"Duplicate episode/frame: {key}")
        seen.add(key)
        s,a=row.get("observation.state"),row.get("action")
        step=bool(prev and prev["episode_index"]==ep and prev["frame_index"]+1==fr)
        dt=row["timestamp"]-prev["timestamp"] if step else 1/fps
        signals={"timestamp_error":max(0,abs(dt-1/fps)-max(1e-4,1e-4/fps)) if math.isfinite(dt) else None,
                 "state_jump":norm(s,prev.get("observation.state")) if step and s and prev.get("observation.state") else None,
                 "action_jump":norm(a,prev.get("action")) if step and a and prev.get("action") else None}
        # No comparison of action to state: their dimensions/units may differ.
        result.append(dict(episode=ep,frame=fr,signals=signals))
        prev=row
    return result

def score(rows,fps):
    points=features(rows,fps)
    if not points:
        raise ValueError("Empty data")
    for name in points[0]["signals"]:
        vals=[p["signals"][name] for p in points if p["signals"][name] is not None]
        if not vals:
            continue
        med=statistics.median(vals)
        scale=max(1e-9,statistics.median(abs(x-med) for x in vals)*1.4826)
        for p in points:
            v=p["signals"][name]
            if v is not None:
                p.setdefault("scores",{})[name]=min(1e6,max(0,(v-med)/scale))
    for p in points:
        scores=p.get("scores",{})
        p["reason"]=max(scores,key=scores.get) if scores else "no_signal"
        p["score"]=scores.get(p["reason"],0)
    return points

def plan(points,budget,fps,seed=0,strategy="diverse",threshold=6):
    if budget<0 or fps<=0:
        raise ValueError("Nonnegative budget and positive fps required")
    radius=max(1,round(fps/2))
    limits={}
    for p in points:
        e=p["episode"]
        lo,hi=limits.get(e,(p["frame"],p["frame"]))
        limits[e]=(min(lo,p["frame"]),max(hi,p["frame"]))
    flags=[p for p in points if p["score"]>=threshold]
    rng=random.Random(seed)
    queue=[]
    def add(p,kind):
        lo,hi=limits[p["episode"]]
        queue.append(dict(p,kind=kind,start=max(lo,p["frame"]-radius),
                          end=min(hi,p["frame"]+radius)))
    def clear(p):
        return all(q["episode"]!=p["episode"] or abs(q["frame"]-p["frame"])>2*radius for q in queue)
    if strategy=="random":
        for p in rng.sample(points,min(budget,len(points))): add(p,"control")
    elif strategy=="score":
        for p in sorted(flags,key=lambda p:(-p["score"],p["episode"],p["frame"]))[:budget]: add(p,"flag")
    elif strategy=="score_nonoverlap":
        for p in sorted(flags,key=lambda p:(-p["score"],p["episode"],p["frame"])):
            if len(queue)>=budget: break
            if clear(p): add(p,"flag")
    elif strategy=="diverse":
        flag_frames=defaultdict(list)
        for p in flags:
            flag_frames[p["episode"]].append(p["frame"])
        for frames in flag_frames.values(): frames.sort()
        def distant_from_flags(p):
            frames=flag_frames[p["episode"]]
            j=bisect_left(frames,p["frame"]-2*radius)
            return j==len(frames) or frames[j]>p["frame"]+2*radius
        controls=[p for p in points if p["score"]<threshold and distant_from_flags(p)]
        reserve=bool(controls and budget and (budget>1 or not flags))
        while len(queue)<budget-int(reserve):
            choices=[p for p in flags if clear(p)]
            if not choices: break
            p=min(choices,key=lambda p:(sum(q["episode"]==p["episode"] for q in queue),
                                       sum(q["reason"]==p["reason"] for q in queue),
                                       -p["score"],p["episode"],p["frame"]))
            add(p,"flag")
        choices=[p for p in controls if clear(p)]
        if reserve and choices:
            add(rng.choice(choices),"control")
    else:
        raise ValueError("Unknown strategy")
    return queue

def report(rows,fps,budget,source,synthetic,seed=0):
    points=score(rows,fps)
    queue=plan(points,budget,fps,seed)
    by_key={(int(r["episode_index"]), int(r["frame_index"])):r for r in rows}
    def vector(v):
        return [x if isinstance(x,(int,float)) and math.isfinite(x) else None for x in v] if isinstance(v,list) else []
    for q in queue:
        q["trace"]=[dict(frame=f, action=vector(r.get("action")), state=vector(r.get("observation.state")))
                    for f in range(q["start"],q["end"]+1) if (r:=by_key.get((q["episode"],f))) is not None]
    return dict(version=1,source=source,synthetic=synthetic,budget=budget,
                frames_per_second=fps,queue=queue,stats=dict(total_frames=len(points),
                episodes=len({p["episode"] for p in points}),
                flagged_frames=sum(p["score"]>=6 for p in points),
                review_windows=len(queue),controls=sum(q["kind"]=="control" for q in queue)),
                caveat="Triage only. No frame is rejected. Scores are within-dataset robust outliers, not calibrated probabilities.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--fixture",action="store_true")
    g.add_argument("--dataset",type=Path)
    p.add_argument("--budget",type=int,default=6)
    p.add_argument("--seed",type=int,default=0)
    p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.dataset and args.output and args.output.resolve().is_relative_to(args.dataset.resolve()):
        p.error("Output must be outside input dataset directory")
    rows,fps=fixture() if args.fixture else load_dataset(args.dataset)
    r=report(rows,fps,args.budget,"Synthetic demo" if args.fixture else args.dataset.name,args.fixture,args.seed)
    value=json.dumps(r,indent=2,allow_nan=False)+"\n"
    if args.output: args.output.write_text(value)
    else: print(value,end="")

if __name__=="__main__":
    main()
