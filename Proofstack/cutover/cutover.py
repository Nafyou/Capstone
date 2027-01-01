"""Cutover — local synthetic doc retrieval consistency benchmark. No model/cloud."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from threading import Event, Lock, Thread
from time import perf_counter_ns, sleep
import argparse, json, statistics, unittest

@dataclass(frozen=True)
class Doc:
    id: int
    tenant: int
    scope: str
    epoch: int
    token: int

SCOPES=('read','admin')
MODES=('inplace','locked','snapshot')
N=320
def seed():
    return {(t,s): tuple(Doc(10000*t+1000*j+i,t,s,0,i%17)
            for i in range(N)) for t in range(16) for j,s in enumerate(SCOPES)}

class Index:
    def __init__(self, mode):
        self.mode=mode
        self.data=seed()
        self.denied=frozenset()
        self.lock=Lock()
    def retrieve(self, tenant, grants, token):
        start=perf_counter_ns()
        if self.mode=='locked':
            with self.lock:
                docs, visited, denied=self._retrieve(tenant, grants, token)
        else:
            docs, visited, denied=self._retrieve(tenant, grants, token)
        return docs,visited,denied,(perf_counter_ns()-start)/1e6
    def _retrieve(self, tenant, grants, token):
        view=self.data
        denied=self.denied if self.mode!='inplace' else frozenset()
        selected=[]
        for scope in sorted(set(grants).intersection(SCOPES)):
            selected.extend(d for d in view.get((tenant,scope),()) if d.id not in denied)
        rank=lambda d: (d.token!=token, min(d.id%1000,N-1-d.id%1000), d.id)
        return sorted(selected,key=rank)[:10],len(selected),denied
    def update(self,key,epoch,crash,paused,resume):
        old=self.data[key]
        self.denied=self.denied | {old[-1].id}
        new=tuple(replace(d,epoch=epoch) for d in old[:-1])
        midpoint=len(old)//2
        mixed=new[:midpoint]+old[midpoint:]
        if self.mode=='inplace':
            self.data[key]=mixed
            paused.set()
            if not resume.wait(10): raise TimeoutError('reader barrier')
            if not crash:self.data[key]=new
        elif self.mode=='locked':
            with self.lock:
                paused.set()
                if not resume.wait(10): raise TimeoutError('reader barrier')
                if not crash:self.data={**self.data,key:new}
        else:
            staged={**self.data,key:new}
            paused.set()
            if not resume.wait(10): raise TimeoutError('reader barrier')
            if not crash:self.data=staged

def evaluate(mode, rounds=24, per_reader=128):
    index=Index(mode)
    lat=[]; end_lat=[]; metrics=Counter()
    for i in range(rounds):
        key=(i//2,SCOPES[i%2]); t,s=key; epoch=i+1
        crash=(i%3==1)
        revoked=index.data[key][-1].id
        paused,resume=Event(),Event()
        writer_error=[]
        def writer():
            try:index.update(key,epoch,crash,paused,resume)
            except BaseException as exc:writer_error.append(exc); paused.set()
        thread=Thread(target=writer)
        thread.start()
        if not paused.wait(5): raise TimeoutError('writer barrier')
        started=[Event() for _ in range(4)]
        def read_batch(j):
            local=[]
            started[j].set()
            for k in range(per_reader):
                token=13 if k%2==0 else (k+j)%17
                local.append(index.retrieve(t,[s],token))
            return local
        try:
            with ThreadPoolExecutor(max_workers=4) as pool:
                jobs=[pool.submit(read_batch,j) for j in range(4)]
                for ev in started:
                    if not ev.wait(5): raise TimeoutError('reader start')
                if mode=='locked':
                    sleep(.02)
                else:
                    for f in jobs:f.result(timeout=5)
                resume.set()
                batches=[f.result(timeout=5) for f in jobs]
        finally:
            resume.set()
            thread.join(10)
        if thread.is_alive() or writer_error: raise RuntimeError(writer_error)
        for batch in batches:
            for docs,visited,denied,ms in batch:
                lat.append(ms)
                metrics['queries']+=1
                metrics['candidates_scored']+=visited
                metrics['cross_scope_hits']+=sum(d.tenant!=t or d.scope!=s for d in docs)
                metrics['revoked_hits']+=sum(d.id==revoked for d in docs)
                versions={d.epoch for d in docs}
                metrics['mixed_version_queries']+=len(versions)>1
                metrics['latest_only_queries']+=versions=={epoch}
                metrics['old_only_queries']+=versions=={0}
                if not crash:
                    metrics['successful_update_queries']+=1
                    metrics['successful_update_old_only']+=versions=={0}
        for token in range(17):
            docs,visited,denied,ms=index.retrieve(t,[s],token)
            end_lat.append(ms)
            metrics['post_queries']+=1
            metrics['post_mixed_versions']+=len({d.epoch for d in docs})>1
            metrics['post_revoked_hits']+=sum(d.id==revoked for d in docs)
            metrics['post_version_errors']+=any(d.epoch!=(0 if crash else epoch) for d in docs)
    def stats(x):
        x=sorted(x)
        return {'p50_ms':statistics.median(x),'p95_ms':x[int(.95*(len(x)-1))],'p99_ms':x[int(.99*(len(x)-1))],'max_ms':max(x)}
    return {'mode':mode,'metrics':dict(metrics),'during_latency':stats(lat),
            'post_latency':stats(end_lat),'rounds':rounds,'aborted_updates':sum(i%3==1 for i in range(rounds)),
            'initial_docs':16*len(SCOPES)*N}

class Tests(unittest.TestCase):
    def test_scope(self):
        for m in MODES:
            idx=Index(m)
            docs,_,_,_=idx.retrieve(2,['read','unknown'],0)
            self.assertTrue(docs)
            self.assertTrue(all(d.tenant==2 and d.scope=='read' for d in docs))
            self.assertFalse(idx.retrieve(2,[],0)[0])
    def test_revoke(self):
        for m in MODES:
            idx=Index(m); key=(2,'read'); rid=idx.data[key][-1].id
            idx.denied=frozenset({rid})
            docs,_,_,_=idx.retrieve(2,['read'],13)
            self.assertEqual(rid in {d.id for d in docs},m=='inplace')
    def test_cutover(self):
        out={m:evaluate(m,rounds=3,per_reader=8)['metrics'] for m in MODES}
        self.assertGreater(out['inplace']['mixed_version_queries'],0)
        self.assertGreater(out['inplace']['revoked_hits'],0)
        for m in ('locked','snapshot'):
            for k in ('mixed_version_queries','revoked_hits','post_version_errors','cross_scope_hits'):
                self.assertEqual(out[m][k],0)
        self.assertGreater(out['snapshot']['successful_update_old_only'],0)
        self.assertEqual(out['locked']['successful_update_old_only'],0)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=24);p.add_argument('--per-reader',type=int,default=128)
    p.add_argument('--output');p.add_argument('--test',action='store_true')
    a=p.parse_args()
    if a.test:
        unittest.main(argv=['cutover'],verbosity=2);return
    if not 3<=a.rounds<=32 or a.per_reader<1:p.error('require rounds in [3,32] and positive per-reader')
    out={'note':'Synthetic local Python threads. Staged updates, injected aborts, not power-loss durability. Barrier deliberately exercises reads during refresh; throughput and latency are not comparable service benchmarks.',
         'results':[evaluate(m,a.rounds,a.per_reader) for m in MODES]}
    for r in out['results']:
        print(json.dumps(r,sort_keys=True))
    if a.output:
        with open(a.output,'w') as f:json.dump(out,f,indent=2)

if __name__=='__main__':main()
