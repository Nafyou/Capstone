"""Reproduce the rounding ablation, locally, with no video or network access."""
import hashlib, json, statistics, struct, sys
from pathlib import Path
from takecheck import load_dataset, score, plan

def audit(root):
    files={"data/chunk-000/file-000.parquet":"9abc0431f12d10c33b5b37b1bf1e6e557c8ae1c8c29fb86658969e48fcbbbf01",
           "meta/info.json":"0b46becc21ad92b117da1e95daf44110bb21d0bde75638b4ad167c8ccd959d38"}
    for path, expected in files.items():
        if hashlib.sha256((root/path).read_bytes()).hexdigest()!=expected:
            raise ValueError("Wrong revision of "+path)
    if len(list((root/"data").rglob("*.parquet")))!=1:
        raise ValueError("Expected just the pinned PushT data file")
    rows,fps=load_dataset(root)
    rows.sort(key=lambda r:(r["episode_index"],r["frame_index"]))
    checked=score(rows,fps)
    errors=[]
    for i,r in enumerate(rows):
        expected=struct.unpack('f',struct.pack('f',r["frame_index"]/fps))[0]
        if r["timestamp"]!=expected: raise ValueError("Not explained by float32 rounding")
        if i and rows[i-1]["episode_index"]==r["episode_index"]:
            if r["frame_index"]!=rows[i-1]["frame_index"]+1: raise ValueError("Gap")
            errors.append(abs(r["timestamp"]-rows[i-1]["timestamp"]-1/fps))
        else: errors.append(0.)
    # Same jump scores and cutoff; remove just the timing tolerance.
    med=statistics.median(errors)
    scale=max(1e-9,1.4826*statistics.median(abs(x-med) for x in errors))
    before=after=0
    for e,p in zip(errors,checked):
        jumps=max(p['scores'].get(k,0.) for k in ('state_jump','action_jump'))
        before+=max(jumps,(e-med)/scale)>=6
        after+=p["score"]>=6
    stats={}
    for strategy in ['score','score_nonoverlap','diverse']:
        q=plan(checked,12,fps,seed=0,strategy=strategy)
        stats[strategy]={'windows':len(q), 'distinct_episodes':len({w['episode'] for w in q}),
                         'controls':sum(w['kind']=='control' for w in q),
                         'overlaps':sum(any(a['episode']==w['episode'] and a['start']<=w['end'] and w['start']<=a['end'] for a in q[:i]) for i,w in enumerate(q))}
    return dict(frames=len(rows), episodes=len({r['episode_index'] for r in rows}),fps=fps,
                scheduled_timestamps_matching_float32=len(errors),max_interval_error_us=max(errors)*1e6,
                before=before,after=after,removed=before-after,review=stats)
if __name__=="__main__": print(json.dumps(audit(Path(sys.argv[1])),indent=2))
