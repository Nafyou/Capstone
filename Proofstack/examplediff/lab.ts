import {readFileSync} from "node:fs";
type Schema={type:string,minimum:number,example:number,description:string};
type Spec={openapi:string,info:{title:string,version:string},paths:{"/preview":{get:{parameters:[{name:string,in:string,schema:Schema}],responses:Record<string,unknown>}}}};
type Policy="zero-empty"|"zero-unlimited";
type Intent={max:number,allowUnlimited:boolean};
const before=JSON.parse(readFileSync(new URL("./before.json",import.meta.url),"utf8")) as Spec;
const after=JSON.parse(readFileSync(new URL("./after.json",import.meta.url),"utf8")) as Spec;
function param(s:Spec){return s.paths["/preview"].get.parameters[0].schema;}
function valid(s:Spec,value:unknown){
  const p=param(s);return typeof value==="number"&&Number.isSafeInteger(value)&&value>=p.minimum&&p.type==="integer";
}
const FIXTURE=["A","B","C","D","E"];
// A fixture server with explicitly chosen policy. Not inferred from descriptions.
function simulator(limit:number,policy:Policy){
 return FIXTURE.slice(0,limit===0&&policy==="zero-unlimited"?FIXTURE.length:limit);
}
const contracts=[
 {limit:0,expected:0},{limit:1,expected:1},{limit:2,expected:2},{limit:20,expected:5}
];
function check(policy:Policy){
 return contracts.map(({limit,expected})=>({limit,expected,actual:simulator(limit,policy).length})).filter(x=>x.expected!==x.actual)
}
function decision(limit:number,policy:Policy|undefined,intent:Intent){
  if(!valid(after,limit)||!Number.isSafeInteger(intent.max)||intent.max<0)return "BLOCK malformed";
  if(limit===0&&!policy)return "HOLD policy unknown";
  if(limit===0&&policy==="zero-unlimited"&&!intent.allowUnlimited)return "BLOCK unintended unlimited";
  if(limit>intent.max)return "BLOCK exceeds cap";
  if(limit===0&&policy==="zero-unlimited"&&FIXTURE.length>intent.max)return "BLOCK exceeds cap";
  return "ALLOW";
}
function page(){
  const old=param(before),latest=param(after);
  return {parameter:"limit",old:old.description,latest:latest.description,example:latest.example,shape:valid(before,old.example)&&valid(after,latest.example)?"PASS":"FAIL",
    semantics:"REVIEW changed description; confirm with contract owner",
    evidence:check("zero-unlimited")};
}
function demo(){
 console.log("01 / OLD AND NEW EXAMPLES VALID?", valid(before,0),valid(after,0));
 console.log("same numeric input:",JSON.stringify({limit:0}));
 console.log("fixture old response:",JSON.stringify(simulator(0,"zero-empty")));
 console.log("fixture new response:",JSON.stringify(simulator(0,"zero-unlimited")));
 console.log("02 / DOC REVIEW:",JSON.stringify(page(),null,2));
 const intent={max:2,allowUnlimited:false};
 console.log("03 / TOOL PROPOSAL limit=0, cap=2");
 for(const policy of ["zero-empty","zero-unlimited",undefined] as const)
   console.log(String(policy),decision(0,policy,intent));
 console.log("explicit bounded request",decision(2,undefined,intent));
}
export {before,after,valid,simulator,check,decision,page};
if(process.argv[1]?.endsWith("/lab.ts"))demo();

