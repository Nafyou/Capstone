import {performance} from "node:perf_hooks";
import {open} from "./gateway.ts";
const N=1024;
const patterns={
 unique:(i:number)=>({org:"org"+i%4,version:"v1",policy:"p1",prompt:"prompt-"+i}),
 scoped:(i:number)=>({org:"org"+i%4,version:"v1",policy:"permission-"+i%128,prompt:"one-identical-prompt"}),
 hot:(i:number)=>({org:"org"+i%4,version:"v1",policy:"p1",prompt:"prompt-"+i%16})
};
const runs=[];
for(const [pattern,job] of Object.entries(patterns)){
 for(let repeat=0;repeat<3;repeat++){
  for(const mode of (repeat%2===0?["naive","coalesce"]:["coalesce","naive"]) as ("naive"|"coalesce")[]){
   const g=await open(mode,16,1200,12);
   try{
    const start=performance.now();
    const rs=await Promise.all(Array.from({length:N},(_,i)=>g.request(job(i))));
    const elapsed=performance.now()-start;
    const latency=rs.filter(r=>r.status===200).map(r=>r.ms).sort((a,b)=>a-b);
    const wrong=rs.filter((r,i)=>{const x=job(i);return r.status===200&&r.body!==JSON.stringify([x.org,x.version,x.policy,x.prompt])}).length;
    runs.push({pattern,mode,repeat,attempts:N,accepted:latency.length,wrong,p95_ms:latency[Math.ceil(latency.length*.95)-1],elapsed_ms:elapsed,...g.stats});
   }finally{await g.close()}
  }
 }
}
const median=(ns:number[])=>ns.sort((a,b)=>a-b)[Math.floor(ns.length/2)];
const summary=[];
for(const pattern of Object.keys(patterns)){
 for(const mode of ["naive","coalesce"]){
  const rows=runs.filter(r=>r.pattern===pattern&&r.mode===mode);
  summary.push({pattern,mode,median_p95_ms:median(rows.map(r=>r.p95_ms)),median_calls:median(rows.map(r=>r.calls)),wrong:rows.reduce((a,r)=>a+r.wrong,0),notAccepted:rows.reduce((a,r)=>a+r.attempts-r.accepted,0)})
 }
}
console.log(JSON.stringify({node:process.version,requestsPerRun:N,upstreamDelayMs:12,slots:16,repeats:3,summary,runs},null,2))
