'use strict';
const {readFileSync}=require('node:fs');
const core=require('./dist/core.js');

const columns=['release','operators','tasks','successes','assisted_tasks','p95_queue_s','p95_assisted_queue_s',
  'service_s_per_success','completion_rate','p95_queue_reduction_vs_1_s',
  'p95_assisted_reduction_vs_1_s','p95_queue_reduction_vs_previous_s','threshold_s',
  'threshold_met','lowest_tested_count_meeting_threshold'];
const safe=s=>/^[\s\u0000-\u001f]*[=+@\-]/.test(s)?"'"+s:s;
function audit(rows,threshold) {
  if(!Number.isFinite(threshold)||threshold<0)throw Error('Threshold must be finite and nonnegative');
  const levels=Array.from({length:8},(_,i)=>core.simulate(rows,i+1));
  const out=[];
  for(const base of levels[0]){
    const records=levels.map((runs,i)=>{
      const run=runs.find(r=>r.release===base.release);
      const assisted=run.jobs.filter(j=>j.service_s>0);
      return {release:safe(run.release),operators:i+1,tasks:run.stats.count,successes:run.stats.success,
        assisted_tasks:assisted.length,p95_queue_s:core.p95(run.jobs.map(j=>j.wait_s)),
        p95_assisted_queue_s:core.p95(assisted.map(j=>j.wait_s)),
        service_s_per_success:run.stats.human_s_per_success,completion_rate:run.stats.completion_rate,
        threshold_s:threshold};
    });
    const first=records.find(r=>r.p95_queue_s<=threshold)?.operators??'';
    for(const [i,r] of records.entries()){
      out.push({...r,p95_queue_reduction_vs_1_s:records[0].p95_queue_s-r.p95_queue_s,
        p95_assisted_reduction_vs_1_s:r.p95_assisted_queue_s===null?null:records[0].p95_assisted_queue_s-r.p95_assisted_queue_s,
        p95_queue_reduction_vs_previous_s:i===0?null:records[i-1].p95_queue_s-r.p95_queue_s,
        threshold_met:r.p95_queue_s<=threshold?1:0,lowest_tested_count_meeting_threshold:first});
    }
  }
  return out;
}
function main(argv){
  if(argv.includes('--help')){console.log('node audit.cjs (--demo | <local.csv>) --threshold SECONDS > report.csv');return;}
  const i=argv.indexOf('--threshold');
  const raw=argv[i+1];
  if(i<0||typeof raw!=='string'||raw.trim()==='')throw Error('Required: --threshold SECONDS');
  const threshold=Number(raw);
  const input=argv.filter((_,j)=>j!==i&&j!==i+1);
  if(input.length!==1||input[0].startsWith('--')&&input[0]!=='--demo')throw Error('Choose --demo or one local CSV path');
  const rows=input[0]==='--demo'?core.fixture():core.parseCsv(readFileSync(input[0],'utf8'));
  process.stdout.write(core.encode(audit(rows,threshold),columns));
}
if(require.main===module){try{main(process.argv.slice(2))}catch(err){console.error(err.message);process.exitCode=1}}
module.exports={audit,columns};
