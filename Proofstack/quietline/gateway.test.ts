import {test} from "node:test";
import assert from "node:assert/strict";
import {open,job} from "./gateway.ts";
test("identical overlapping calls share upstream work",async()=>{
 const g=await open("coalesce",4,20,100);
 try{const r=await Promise.all(Array.from({length:20},()=>g.request(job(0))));
 assert.ok(r.every(x=>x.status===200&&x.body===r[0].body));assert.equal(g.stats.calls,1);assert.equal(g.stats.joins,19)
 }finally{await g.close()}
});
test("tenant version and policy never share",async()=>{
 const g=await open("coalesce",4,20,100);
 try{const a=job(0);const jobs=[a,{...a,org:"other"},{...a,version:"v2"},{...a,policy:"other"}];const r=await Promise.all(jobs.map(j=>g.request(j)));
 assert.equal(g.stats.calls,4);
 assert.deepEqual(r.map(x=>JSON.parse(x.body)),jobs.map(x=>[x.org,x.version,x.policy,x.prompt]));
 }finally{await g.close()}
});
test("overload rejects excess distinct requests",async()=>{
 const g=await open("coalesce",1,2,100);
 try{const r=await Promise.all(Array.from({length:8},(_,i)=>g.request(job(i))));
 assert.equal(r.filter(x=>x.status===200).length,2);assert.equal(r.filter(x=>x.status===503).length,6);assert.equal(g.stats.peak,1)
 }finally{await g.close()}
});
test("failure fanout, no poisoned in-flight entry",async()=>{
 const g=await open("coalesce",2,10,80);
 try{const j={...job(0),prompt:"FAIL"};
 assert.ok((await Promise.all([g.request(j),g.request(j)])).every(x=>x.status===502));
 assert.equal(g.stats.calls,1);
 assert.equal((await g.request(j)).status,502);
 assert.equal(g.stats.calls,2)
 }finally{await g.close()}
});
test("one abort does not cancel others",async()=>{
 const g=await open("coalesce",2,10,200);const control=new AbortController();
 try{const a=g.request(job(0),control.signal).catch(e=>e.name);const b=g.request(job(0));await new Promise(r=>setTimeout(r,80));control.abort();
 assert.equal(await a,"AbortError");assert.equal((await b).status,200);assert.equal(g.stats.calls,1)
 }finally{await g.close()}
});
test("invalid request rejected and no work",async()=>{
 const g=await open("coalesce");
 try{assert.equal((await g.request({...job(0),org:""})).status,400);assert.equal(g.stats.calls,0)}finally{await g.close()}
});

