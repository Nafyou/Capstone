'use strict';
const assert=require('node:assert/strict');
const test=require('node:test');
const {spawnSync}=require('node:child_process');
const core=require('./dist/core.js');
const {audit}=require('./audit.cjs');
const run=(...args)=>spawnSync(process.execPath,[__dirname+'/audit.cjs',...args],{encoding:'utf8'});
test('all staffing levels and release-specific threshold',()=>{
  const rows=audit(core.fixture(),120);
  assert.equal(rows.length,16);
  const burst=rows.filter(r=>r.release==='II');
  assert.deepEqual(burst.map(r=>r.p95_queue_s),[420,180,120,60,60,60,60,0]);
  assert.ok(burst.every(r=>r.lowest_tested_count_meeting_threshold===3));
  assert.ok(burst.every(r=>r.completion_rate===7/8&&r.service_s_per_success===480/7));
});
test('CLI emits 16 data rows; threshold required',()=>{
  const r=run('--demo','--threshold','120');
  assert.equal(r.status,0,r.stderr);assert.equal(r.stdout.trim().split('\n').length,17);
  for(const args of [['--demo'],['--demo','--threshold','NaN'],['--demo','--threshold','-1']])assert.notEqual(run(...args).status,0);
});
test('real example CSV CLI',()=>{
  const r=run(__dirname+'/example.csv','--threshold','120');
  assert.equal(r.status,0,r.stderr);assert.equal(r.stdout.trim().split('\n').length,17);
});
test('spreadsheet injection, no assistance, no successes, impossible target',()=>{
  const rows=core.fixture().map(r=>({...r,release:r.release==='I'?' =evil':'II',
    completed:0,service_s:r.release==='I'?0:r.service_s}));
  const out=audit(rows,0);
  assert.equal(out[0].release,"'=evil");
  assert.equal(out[0].service_s_per_success,null);
  assert.equal(out[0].p95_assisted_queue_s,null);
  const many=Array.from({length:9},(_,i)=>({release:'A',robot:'R'+i,request_s:0,service_s:100,completed:1,task_s:100}));
  many.push({...many[0],release:'B'});
  assert.equal(audit(many,0)[0].lowest_tested_count_meeting_threshold,'');
});
