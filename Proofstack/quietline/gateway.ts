import http from "node:http";
import {performance} from "node:perf_hooks";
type Job={org:string,version:string,policy:string,prompt:string};
type Stats={calls:number,peak:number,rejected:number,joins:number,active:number,waiters:number,waiterPeak:number,waiterRejects:number};
export function start(mode:"coalesce"|"naive",concurrency=16,bound=1200,delay=20){
 const stats:Stats={calls:0,peak:0,rejected:0,joins:0,active:0,waiters:0,waiterPeak:0,waiterRejects:0};
 const inflight=new Map<string,Promise<string>>();
 const queue:(()=>void)[]=[];
 function submit(j:Job){
  if(stats.active+queue.length>=bound){stats.rejected++;return Promise.reject(new Error("overload"))}
  return new Promise<string>((resolve,reject)=>{
   const task=()=>{
    stats.active++;stats.calls++;stats.peak=Math.max(stats.peak,stats.active);
    setTimeout(()=>{
     stats.active--;
     if(j.prompt==="FAIL")reject(new Error("upstream"));
     else resolve(JSON.stringify([j.org,j.version,j.policy,j.prompt]));
     queue.shift()?.()
    },delay)
   };
   if(stats.active<concurrency)task();else queue.push(task)
  })
 }
 const server=http.createServer(async(req,res)=>{
  if(req.method!=="POST"||req.url!=="/infer"){res.writeHead(404).end();return}
  if(stats.waiters>=2048){stats.waiterRejects++;res.writeHead(503).end();return}
  stats.waiters++;stats.waiterPeak=Math.max(stats.waiterPeak,stats.waiters);
  let body="";
  try{
   for await(const chunk of req){body+=chunk;if(body.length>4096){res.writeHead(413).end();return}}
   const j=JSON.parse(body);
   if(!j||Object.keys(j).length!==4||!["org","version","policy","prompt"].every(k=>typeof j[k]==="string"&&j[k].length>0&&j[k].length<=1024)){res.writeHead(400).end();return}
   // identity is an already authenticated INPUT in a real edge authorization layer.
   const key=JSON.stringify([j.org,j.version,j.policy,j.prompt]);
   let p=mode==="coalesce"?inflight.get(key):undefined;
   if(p)stats.joins++;
   else{
    p=submit(j);
    if(mode==="coalesce"){
     inflight.set(key,p);
     // no rejection leaks, no persistent cache
     p.then(()=>inflight.delete(key),()=>inflight.delete(key))
    }
   }
   try{
    const result=await p;
    if(!res.destroyed)res.writeHead(200,{"content-type":"application/json"}).end(result)
   }catch(e){
    if(!res.destroyed)res.writeHead((e as Error).message==="overload"?503:502).end()
   }
  }catch(e){if(!res.destroyed)res.writeHead(400).end()}finally{stats.waiters--}
 });
 return {server,stats,inflight};
}
export async function open(mode:"coalesce"|"naive",concurrency=16,bound=1200,delay=20){
 const g=start(mode,concurrency,bound,delay);
 await new Promise<void>(r=>g.server.listen(0,"127.0.0.1",r));
 const port=(g.server.address() as {port:number}).port;
 // Shared HTTP client options; enough sockets for an overlapping burst.
 const agent=new http.Agent({keepAlive:true,maxSockets:256});
 async function request(j:Job,signal?:AbortSignal){
  const start=performance.now();
  return new Promise<{status:number,body:string,ms:number}>((resolve,reject)=>{
   const req=http.request({host:"127.0.0.1",port,path:"/infer",method:"POST",agent,signal,headers:{"content-type":"application/json"}},res=>{
    let body="";res.on("data",x=>body+=x);res.on("end",()=>resolve({status:res.statusCode!,body,ms:performance.now()-start}))
   });
   req.on("error",reject);req.end(JSON.stringify(j))
  })
 }
 const close=async()=>{agent.destroy();await new Promise<void>(r=>g.server.close(()=>r()))};
 return {...g,request,close}
}
export const job=(i:number):Job=>({org:"org"+i%4,version:"v1",policy:"p1",prompt:"prompt"+i%16});
async function bench(mode:"coalesce"|"naive"){
 const g=await open(mode,16,1200,30);
 const before=performance.now();
 try{
  const results=await Promise.all(Array.from({length:1024},(_,i)=>g.request(job(i))));
  const times=results.filter(r=>r.status===200).map(r=>r.ms).sort((a,b)=>a-b);
  const failures=results.filter((r,i)=>r.status!==200||r.body!==JSON.stringify([job(i).org,job(i).version,job(i).policy,job(i).prompt])).length;
  return {mode,requests:results.length,failures,p95_ms:times[Math.ceil(times.length*.95)-1],duration_ms:performance.now()-before,...g.stats}
 }finally{await g.close()}
}
if(process.argv[1]?.endsWith("/gateway.ts")){
 const runs=[];
 for(let i=0;i<3;i++){
  // alternate order to lessen warmup effects
  for(const mode of (i%2===0?["naive","coalesce"]:["coalesce","naive"]) as ("naive"|"coalesce")[])runs.push(await bench(mode))
 }
 console.log(JSON.stringify({node:process.version,trace:"1024 requests, 16 distinct complete keys, 16 upstream slots, 30ms simulated work, 256 HTTP sockets, local loopback",runs},null,2))
}

