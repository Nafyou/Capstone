import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createRequire} from 'node:module';
import vm from 'node:vm';
const require=createRequire(import.meta.url),G=require('./dist/core.js');
const rows=G.fixture();
assert.equal(rows.length,20);
let runs=G.simulate(rows,1);
assert.deepEqual(runs.map(r=>r.stats.downtime_s),[720,2160]);
assert.deepEqual(runs.map(r=>r.stats.wait_s),[0,1680]);
assert.deepEqual(runs[1].jobs.map(x=>x.wait_s),[0,60,120,180,240,300,360,420]);
assert.deepEqual(runs.map(r=>r.stats.success),[11,7]);
assert.deepEqual(runs.map(r=>r.stats.failed),[1,1]);
assert.deepEqual(runs.map(r=>r.stats.p95_s),[120,520]);
assert.deepEqual(runs.map(r=>r.stats.human_s_per_success),[720/11,480/7]);
assert.deepEqual(G.simulate(rows,2).map(r=>r.stats.downtime_s),[720,1200]);
assert.deepEqual(G.simulate(rows,8).map(r=>r.stats.downtime_s),[720,480]);
for(let h=1;h<=8;h++){
  const compare=G.simulate(rows,h);
  for(const r of compare){
    for(let i=0;i<h;i++){
      const jobs=r.jobs.filter(j=>j.helper===i);
      for(let k=1;k<jobs.length;k++)assert.ok(jobs[k].assist_start_s>=jobs[k-1].assist_end_s);
    }
    assert.equal(r.stats.wait_s+r.stats.labor_s,r.stats.task_downtime_s);
    assert.equal(r.stats.downtime_s,r.stats.task_downtime_s); // fixture has distinct robots per release
  }
}
const edge=[{release:'old',robot:'__proto__',request_s:0,service_s:60,completed:0,task_s:60},
{release:'old',robot:'__proto__',request_s:0,service_s:60,completed:0,task_s:60},
{release:'new',robot:'r',request_s:0,service_s:0,completed:1,task_s:2}];
runs=G.simulate(edge,1);
assert.equal(runs[0].stats.task_downtime_s,180);
assert.equal(runs[0].stats.downtime_s,120);
assert.ok(runs[0].stats.overlap);
assert.equal(runs[0].stats.human_s_per_success,null);
assert.equal(runs[1].stats.human_s_per_success,0);
assert.equal(runs[1].jobs[0].helper,-1);
assert.equal(runs[1].stats.downtime_s,0);
assert.equal(G.p95([]),null);
assert.equal(G.p95([3,1,4,2]),4);
assert.equal(G.unionLength([[0,4],[6,9],[2,7],[11,12]]),10);
assert.deepEqual(G.parseCsv(G.encode(rows,G.columns)),rows);
const csv='\uFEFFrelease,robot,request_s,service_s,completed,task_s\r\n"old,x","robot""A",0,.5,0,.5\r\n"new",r,0,0,1,2\r\n';
const parsed=G.parseCsv(csv);
assert.equal(parsed[0].release,'old,x');assert.equal(parsed[0].robot,'robot"A');
assert.throws(()=>G.parseCsv(csv.replace('0,.5,0,.5','0,.5,0,0')),/must be at least/);
assert.throws(()=>G.parseCsv(csv.replace('0,.5,0,.5','0,.5,2,.5')),/completed must/);
assert.throws(()=>G.parseCsv(csv.replace('0,.5,0,.5','0,NaN,0,.5')),/Invalid service/);
assert.throws(()=>G.parseCsv(csv.replace('"new"','"old,x"')),/exactly two/);
assert.throws(()=>G.parseCsv(csv.replace('"new"','"new')),/Unclosed quoted/);
assert.throws(()=>G.simulate(rows,0),/Staffing/);
const safe=G.exportRuns(G.simulate([{...edge[0],release:'=1+1'},edge[2]],1));
assert.ok(safe.includes("'=1+1"));
assert.ok(safe.startsWith('release,robot,request_s,service_s,completed,task_s,operator,assist_start_s,assist_end_s,wait_s,downtime_s,total_s'));
console.log('Model: fixture arithmetic, 8 staffing levels, disjoint assignments, overlap dedup, zero assistance/completion, CSV parsing and safe export PASS');

// Exercise the actual browser entrypoint script with local mocked DOM; no browser, no rendering claims.
const nodes=new Map();
class Node {
  constructor(){this.attributes={};this.classList={toggle:()=>{}};this.innerHTML='';this.textContent='';this.value='';this.hidden=false;}
  setAttribute(k,v){this.attributes[k]=v;} click(){this.onclick?.({target:this})}
}
const get=id=>{if(!nodes.has(id))nodes.set(id,new Node());return nodes.get(id)};
const callbacks=[];
const html=fs.readFileSync(new URL('./dist/index.html',import.meta.url),'utf8');
const js=html.match(/<script>\n([\s\S]*?)<\/script>/)[1];
vm.runInNewContext(js,{window:{ShiftGlass:G},document:{getElementById:get,createElement:()=>new Node()},matchMedia:()=>({matches:true}),requestAnimationFrame:fn=>callbacks.push(fn),URL:{createObjectURL:()=>'',revokeObjectURL:()=>{}},Blob,setTimeout:()=>{}});
assert.ok(get('queueCards').innerHTML.includes('<b>12</b>'));
assert.ok(get('queueCards').innerHTML.includes('<b>36</b>'));
assert.ok(get('reliabilityCards').innerHTML.includes('91.7'));
assert.ok(get('reliabilityCards').innerHTML.includes('87.5'));
assert.ok(get('chart').innerHTML.includes('dominates'));
assert.ok(get('fleet1').attributes['aria-label'].includes('7 queued'));
get('staff').oninput({target:{value:'8'}});
assert.ok(get('queueCards').innerHTML.includes('<b>8</b>'));
assert.ok(get('fleet1').attributes['aria-label'].includes('8 serving'));
get('tabReliability').click();assert.equal(get('queueView').hidden,true);assert.equal(get('reliabilityView').hidden,false);
get('tabQueue').click();assert.equal(get('queueView').hidden,false);
get('scrub').oninput({target:{value:'1000'}});
assert.ok(get('fleet1').attributes['aria-label'].includes('7 done'));
get('restart').click();assert.ok(get('fleet1').attributes['aria-label'].includes('8 serving'));
get('resetData').click();
await get('upload').onchange({target:{files:[{size:csv.length,text:async()=>csv}]}});
assert.ok(get('source').attributes['aria-label'].includes('local CSV'));
assert.ok(get('queueCards').innerHTML.includes('old,x'));
await get('upload').onchange({target:{files:[{size:4,text:async()=> 'bad'}]}});
assert.ok(get('source').attributes['aria-label'].includes('rejected'));
assert.ok(get('queueCards').innerHTML.includes('old,x'));
for(const id of ['sample','export']) get(id).click();
console.log('UI entrypoint: initialization, staff slider, both tabs, scrub/replay, local CSV load/error, downloads PASS (mocked DOM, no visual validation)');
