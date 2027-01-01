'use strict';
const assert=require('node:assert/strict'),test=require('node:test'),{spawnSync}=require('node:child_process');
const {mkdtempSync,writeFileSync,rmSync}=require('node:fs'),{tmpdir}=require('node:os'),{join}=require('node:path');
const {audit,demo}=require('./pool.cjs');
const core=require('./dist/core.js');
const row=(release,request_s,service_s,completed=1,robot=release+'-r')=>({release,robot,request_s,service_s,completed,task_s:60+service_s});
test('one shared desk, 59s old release cross delay, two isolated have zero delay',()=>{
 const r=audit(demo());
 assert.equal(r.same_staffing_capacity,false);assert.deepEqual(r.jobs.map(j=>j.cross_delay_s),[0,59]);
 assert.deepEqual(r.jobs.map(j=>j.isolated_wait_s),[0,0]);assert.deepEqual(r.jobs.map(j=>j.completed),[1,1]);
});
test('two shared operators vs two isolated, equal capacity, no cross delay in simple example',()=>{
 const r=audit(demo(),2,1);assert.equal(r.same_staffing_capacity,true);assert.deepEqual(r.jobs.map(j=>j.wait_s),[0,0]);assert.deepEqual(r.jobs.map(j=>j.cross_delay_s),[0,0]);
});
test('equal staffed slots can still harm a release compared with split queues',()=>{
 const rows=[row('new',0,60,1,'new-r1'),row('new',0,60,1,'new-r2'),row('old',1,20)];
 const r=audit(rows,2,1);assert.equal(r.same_staffing_capacity,true);
 assert.deepEqual(r.jobs.map(j=>j.wait_s),[0,0,59]);assert.deepEqual(r.jobs.map(j=>j.isolated_wait_s),[0,60,0]);
});
test('zero service bypasses operators; tie order is source row order; no conflict control',()=>{
 const r=audit([row('old',0,10,0),row('new',0,0,1,'new-r1'),row('new',0,5,1,'new-r2'),row('old',20,1)]);
 assert.deepEqual(r.jobs.map(j=>j.wait_s),[0,0,10,0]);assert.deepEqual(r.jobs.map(j=>j.completed),[0,1,1,1]);
 const q=audit([row('old',0,10),row('new',10,1)]);
 assert.ok(q.jobs.every(j=>j.cross_delay_s===0));
});
test('release-wide p95 masks cross delay when most requests need no help',()=>{
 const r=audit([row('new',0,60),row('old',1,1),...Array.from({length:20},(_,i)=>row('old',2+i,0,1,'old-r'+(i+2)))]);
 const old=r.releases.find(s=>s.release==='old');
 assert.equal(old.p95_shared_all_s,0);assert.equal(old.p95_shared_assisted_s,59);assert.equal(old.cross_delay_s,59);
 const z=audit([row('old',0,0),row('new',0,0)]);
 assert.ok(z.releases.every(s=>s.p95_shared_assisted_s===null&&s.cross_delay_s===0));
});
test('CLI uses real input parser, requires explicit common clock and validates operator counts',()=>{
 const dir=mkdtempSync(join(tmpdir(),'sg-pool-'));try{
 const f=join(dir,'tasks.csv');writeFileSync(f,core.encode(demo(),core.columns));
 const run=(...args)=>spawnSync(process.execPath,[__dirname+'/pool.cjs',...args],{encoding:'utf8'});
 assert.notEqual(run(f).status,0);
 const r=run(f,'--common-clock','--operators','2','--json');assert.equal(r.status,0,r.stderr);assert.equal(JSON.parse(r.stdout).same_staffing_capacity,true);
 assert.notEqual(run(f,'--common-clock','--operators','9').status,0);
 writeFileSync(f,'bad,csv\na,b\n');assert.notEqual(run(f,'--common-clock').status,0);
 const d=run('--demo');assert.equal(d.status,0,d.stderr);assert.match(d.stdout,/59s/);
 }finally{rmSync(dir,{recursive:true,force:true})}
});
