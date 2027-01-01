'use strict';
// Concurrent, fixed-trace replay using the exact ShiftGlass CSV schema.
const {readFileSync}=require('node:fs');
const core=require('./dist/core.js');
function replay(rows,operators){
  if(!Number.isInteger(operators)||operators<1||operators>8)throw Error('Operators must be 1–8');
  const free=Array(operators).fill(0);
  return [...rows].sort((a,b)=>a.request_s-b.request_s||a.index-b.index).map(r=>{
    let helper=-1,start=r.request_s,end=start;
    if(r.service_s>0){
      helper=free.indexOf(Math.min(...free));
      start=Math.max(start,free[helper]);end=start+r.service_s;free[helper]=end;
    }
    const wait_s=start-r.request_s;
    return {...r,helper,assist_start_s:start,assist_end_s:end,wait_s,total_s:r.task_s+wait_s};
  });
}
function audit(rows,operators=1,isolated=1){
  // Validate any callers using core's actual parser; preserve input order as a tie-break.
  rows=core.parseCsv(core.encode(rows,core.columns));
  const releases=[...new Set(rows.map(r=>r.release))];
  const combined=replay(rows,operators);
  const alone=core.simulate(rows,operators).flatMap(r=>r.jobs);
  const split=core.simulate(rows,isolated).flatMap(r=>r.jobs);
  const byIndex=rs=>new Map(rs.map(r=>[r.index,r]));
  const A=byIndex(alone),S=byIndex(split);
  const jobs=combined.map(r=>({...r,
    alone_wait_s:A.get(r.index).wait_s,
    isolated_wait_s:S.get(r.index).wait_s,
    cross_delay_s:r.wait_s-A.get(r.index).wait_s,
    combined_minus_isolated_wait_s:r.wait_s-S.get(r.index).wait_s}));
  const releaseStats=releases.map(release=>{
    const all=jobs.filter(j=>j.release===release),help=all.filter(j=>j.service_s>0);
    const sum=(list,k)=>list.reduce((s,j)=>s+j[k],0);
    const p95=(list,k)=>core.p95(list.map(j=>j[k]));
    return {release,tasks:all.length,assisted:help.length,completion_rate:sum(all,'completed')/all.length,
      labor_s:sum(all,'service_s'),shared_wait_s:sum(all,'wait_s'),alone_wait_s:sum(all,'alone_wait_s'),
      isolated_wait_s:sum(all,'isolated_wait_s'),cross_delay_s:sum(all,'cross_delay_s'),
      delayed_assists:help.filter(j=>j.cross_delay_s>0).length,max_cross_delay_s:help.length?Math.max(...help.map(j=>j.cross_delay_s)):null,
      p95_shared_all_s:p95(all,'wait_s'),p95_shared_assisted_s:p95(help,'wait_s'),
      p95_alone_assisted_s:p95(help,'alone_wait_s'),p95_isolated_assisted_s:p95(help,'isolated_wait_s')};
  });
  return {shared_operators:operators,isolated_operators_each:isolated,isolated_total_operators:isolated*2,
    same_staffing_capacity:operators===isolated*2,jobs,releases:releaseStats};
}
function demo(){
  return core.parseCsv('release,robot,request_s,service_s,completed,task_s\nnew,N1,0,60,1,80\nold,O1,1,20,1,50\n');
}
const fmt=x=>x===null?'n/a':String(Math.round(x*1000)/1000);
function report(r){
  const lines=[
    'ShiftGlass · shared operator desk audit',
    'FIXED-TRACE FIFO REPLAY — not an outcome or causal forecast.',
    `Shared: ${r.shared_operators} operator(s). Isolated: ${r.isolated_operators_each} per release (${r.isolated_total_operators} total).`,
    r.same_staffing_capacity?'Matched slots: the same number of operators available over the same replay interval.':'Unequal slots: comparisons to isolated queues change total staffing capacity.',
    'Alone = each release replayed without the other, using the full shared capacity.',
    'Cross delay = shared wait minus alone wait for the SAME input task.',
    'Assistance service, arrivals and observed completion outcomes are held fixed.',
    ''];
  for(const s of r.releases)lines.push(`Release ${JSON.stringify(s.release)} | ${s.assisted}/${s.tasks} assisted | ${s.delayed_assists} delayed | ${s.labor_s}s service unchanged`,
    `  Queue seconds summed: shared ${fmt(s.shared_wait_s)} / alone ${fmt(s.alone_wait_s)} / isolated ${fmt(s.isolated_wait_s)}`,
    `  Net cross delay: ${fmt(s.cross_delay_s)}s | largest paired delay: ${fmt(s.max_cross_delay_s)}s`,
    `  P95 wait (all / assisted): ${fmt(s.p95_shared_all_s)} / ${fmt(s.p95_shared_assisted_s)}s | alone assisted ${fmt(s.p95_alone_assisted_s)}s | isolated assisted ${fmt(s.p95_isolated_assisted_s)}s`,
    `  Recorded completion unchanged: ${fmt(100*s.completion_rate)}%`, '');
  return lines.join('\n');
}
function main(argv){
  if(argv.includes('--help')){console.log('node pool.cjs (--demo|<local.csv>) --operators N [--isolated-per-release N] [--common-clock] [--json]\nFor local CSV, --common-clock certifies both releases occupied the same concurrent observation clock and share a queueable service resource. Default: 1 shared, 1 operator per isolated release.');return;}
  let n=1,i=1,clock=false,json=false,input;
  for(let k=0;k<argv.length;k++){
    const a=argv[k];if(a==='--operators'||a==='--isolated-per-release'){
      const s=argv[++k];if(!/^[1-8]$/.test(s||''))throw Error(a+' requires integer 1–8');if(a==='--operators')n=Number(s);else i=Number(s);
    }else if(a==='--common-clock')clock=true;
    else if(a==='--json')json=true;
    else if((a==='--demo'||!a.startsWith('--'))&&!input)input=a;else throw Error('Unexpected argument: '+a);
  }
  if(!input)throw Error('Choose --demo or one CSV path; see --help');
  if(input!=='--demo'&&!clock)throw Error('Refusing to combine releases without --common-clock; only acknowledge if request_s shares a real concurrent observation clock.');
  const rows=input==='--demo'?demo():core.parseCsv(readFileSync(input,'utf8'));
  const r=audit(rows,n,i);console.log(json?JSON.stringify(r,null,2):report(r));
}
if(require.main===module){try{main(process.argv.slice(2))}catch(e){console.error(e.message);process.exitCode=1}}
module.exports={audit,demo,report};
