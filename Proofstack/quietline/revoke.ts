import http from "node:http";
import {once} from "node:events";
type Mode="start-only"|"delivery-guard";
export async function runRace(mode:Mode,n=64){
 if(n<2||n>256)throw Error("fixture requires 2–256 waiters");
 let generation=1,allowed=true,entered=0,upstream=0;
 // A local fixture authorization service. One cohort loses access; another has its own scope.
 let release!:()=>void,allArrived!:()=>void;
 const gate=new Promise<void>(r=>release=r),arrived=new Promise<void>(r=>allArrived=r);
 const inFlight=new Map<string,Promise<string>>();
 const server=http.createServer(async(req,res)=>{
  const group=req.url==="/infer/revoked"?"revoked":req.url==="/infer/retained"?"retained":null;
  if(req.method!=="GET"||!group){res.writeHead(404).end();return}
  const starting=group==="revoked"?generation:0;
  if(group==="revoked"&&!allowed){res.writeHead(403).end();return}
  const key=JSON.stringify([group,starting,"model-v1","prompt"]);
  let pending=inFlight.get(key);
  if(!pending){upstream++;pending=gate.then(()=>JSON.stringify({scope:group,value:"fixture output"}));inFlight.set(key,pending)}
  if(++entered===2*n)allArrived();
  const body=await pending;
  // Authorize at egress, not merely when joining. In Node this check and write run
  // synchronously with respect to this fixture's in-process permission update.
  if(mode==="delivery-guard"&&group==="revoked"&&(!allowed||generation!==starting)){res.writeHead(403).end();return}
  res.writeHead(200,{"content-type":"application/json"}).end(body);
 });
 server.listen(0,"127.0.0.1");await once(server,"listening");
 const port=(server.address() as {port:number}).port;
 const client=new http.Agent({maxSockets:2*n,keepAlive:true});
 const request=(group:string)=>new Promise<{status:number,body:string}>((resolve,reject)=>{
  const req=http.get({host:"127.0.0.1",port,path:"/infer/"+group,agent:client},res=>{
   let body="";res.on("data",x=>body+=x);res.on("end",()=>resolve({status:res.statusCode!,body}))
  });
  req.on("error",reject)
 });
 try{
  const revoked=Array.from({length:n},()=>request("revoked")),retained=Array.from({length:n},()=>request("retained"));
  // Deterministic barrier: all callers entered under valid start permissions, nothing yet returned.
  let timeout:ReturnType<typeof setTimeout>;
  try{await Promise.race([arrived,new Promise((_,reject)=>{timeout=setTimeout(()=>reject(Error("waiter barrier timeout")),10000)})])}finally{clearTimeout(timeout!)}
  allowed=false;generation++;release();
  const [a,b]=await Promise.all([Promise.all(revoked),Promise.all(retained)]);
  const fresh=await request("revoked");
  return {mode,revoked:n,retained:n,upstream,joined:entered-upstream,wronglyReleased:a.filter(x=>x.status===200).length,revokedDenied:a.filter(x=>x.status===403).length,retainedAccepted:b.filter(x=>x.status===200&&JSON.parse(x.body).scope==="retained").length,freshDenied:fresh.status===403}
 }finally{
  release();client.destroy();await new Promise<void>(r=>server.close(()=>r()))
 }
}
if(process.argv[1]?.endsWith("/revoke.ts"))console.log(JSON.stringify({fixture:"all 128 requests start before revocation; release barrier after revocation",results:[await runRace("start-only"),await runRace("delivery-guard")]},null,2))
