"""Exact labels on toy generated anomalies; 100 deterministic random seeds."""
import json
from takecheck import fixture, score, plan
truth=[(0,50,100),(1,50,100),(2,75,75),(3,120,120)]
rare=(4,70,90)

def intersects(q,t):
    e,a,b=t
    return q["episode"]==e and q["start"]<=b and q["end"]>=a

def metrics(q):
    return dict(events_found=sum(any(intersects(x,t) for x in q) for t in truth),
                rare_good_reviewed=int(any(intersects(x,rare) for x in q)),
                duplicate_windows=sum(any(x["episode"]==y["episode"] and x["start"]<=y["end"] and x["end"]>=y["start"] for y in q[:i]) for i,x in enumerate(q)),
                windows=len(q))
def run():
    rows,fps=fixture()
    pts=score(rows,fps)
    results=[]
    for budget in (3,6):
        for strategy in ("score","score_nonoverlap","random","diverse"):
            seeds=range(100) if strategy in ("random","diverse") else range(1)
            m=[metrics(plan(pts,budget,fps,s,strategy)) for s in seeds]
            results.append(dict(budget=budget,strategy=strategy,trials=len(m),
                                **{k:sum(x[k] for x in m)/len(m) for k in m[0]}))
    return results
if __name__=="__main__":
    print(json.dumps(run(),indent=2))
