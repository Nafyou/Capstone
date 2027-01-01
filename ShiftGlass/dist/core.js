/* ShiftGlass computation — dependency-free, browser and Node. */
(function (global,factory) {
  const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else global.ShiftGlass=api;
})(typeof globalThis==='object'?globalThis:this,()=> {
  'use strict';
  const columns=['release','robot','request_s','service_s','completed','task_s'];
  function csvRows(text) {
    let rows=[],row=[],field='',quoted=false,closed=false;
    text=String(text).replace(/^\uFEFF/,'');
    for(let i=0;i<text.length;i++){
      const c=text[i];
      if(quoted){if(c==='"'){if(text[i+1]==='"'){field+='"';i++;}else{quoted=false;closed=true;}}else field+=c;continue}
      if(closed&&c!==','&&c!=='\r'&&c!=='\n')throw Error('Unexpected text after quoted CSV field');
      if(c==='"'){if(field.length||closed)throw Error('Unexpected quote in CSV field');quoted=true;continue}
      if(c===','){row.push(field);field='';closed=false;continue}
      if(c==='\n'||c==='\r'){if(c==='\r'&&text[i+1]==='\n')i++;row.push(field);if(row.some(s=>s!==''))rows.push(row);row=[];field='';closed=false;continue}
      field+=c;
    }
    if(quoted)throw Error('Unclosed quoted CSV field');
    row.push(field);if(row.some(s=>s!==''))rows.push(row);
    return rows;
  }
  function normalize(rows){
    if(!Array.isArray(rows)||!rows.length||rows.length>20000)throw Error('Choose CSV with 1–20,000 task rows');
    const releases=new Set();
    const data=rows.map((r,i)=>{
      const release=String(r.release??'').trim(),robot=String(r.robot??'').trim();
      if(!release||!robot||release.length>100||robot.length>100)throw Error('Every task needs a release and robot identifier');
      releases.add(release);
      const number=k=>{const x=r[k];if(typeof x!=='number'&&(typeof x!=='string'||x.trim()===''))throw Error('Missing '+k);const v=Number(x);if(!Number.isFinite(v)||v<0||v>1e9)throw Error('Invalid '+k);return v;};
      const request_s=number('request_s'),service_s=number('service_s'),completed=number('completed'),task_s=number('task_s');
      if(completed!==0&&completed!==1)throw Error('completed must be 0 or 1');
      if(service_s>task_s)throw Error('task_s includes service_s and must be at least as large');
      return {release,robot,request_s,service_s,completed,task_s,index:i};
    });
    if(releases.size!==2)throw Error('Provide exactly two releases');
    return data;
  }
  function parseCsv(text){
    const rows=csvRows(text);if(rows.length<2)throw Error('CSV has no task rows');
    const header=rows.shift().map(x=>x.trim());
    if(header.length!==columns.length||new Set(header).size!==columns.length||columns.some(x=>!header.includes(x)))throw Error('Expected columns '+columns.join(', '));
    return normalize(rows.map((r,i)=>{if(r.length!==header.length)throw Error('Wrong column count in row '+(i+2));return Object.fromEntries(header.map((h,j)=>[h,r[j]]))}));
  }
  function fixture(){
    const base=Array.from({length:12},(_,i)=>({release:'I',robot:'R'+(i+1),request_s:i*300,service_s:60,completed:i===10?0:1,task_s:120}));
    const burst=Array.from({length:8},(_,i)=>({release:'II',robot:'R'+(i+1),request_s:0,service_s:60,completed:i===7?0:1,task_s:100}));
    return normalize([...base,...burst]);
  }
  function p95(values){if(!values.length)return null;return [...values].sort((a,b)=>a-b)[Math.ceil(values.length*.95)-1]}
  function unionLength(intervals){
    if(!intervals.length)return 0;
    intervals.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);let [start,end]=intervals[0],sum=0;
    for(const [a,b] of intervals.slice(1)){if(a<=end)end=Math.max(end,b);else{sum+=end-start;start=a;end=b}}
    return sum+end-start;
  }
  function simulate(rows,operators){
    if(!Number.isInteger(operators)||operators<1||operators>8)throw Error('Staffing needs 1–8 operators');
    const data=normalize(rows),releases=[...new Set(data.map(r=>r.release))];
    return releases.map(release=>{
      const free=Array(operators).fill(0),jobs=data.filter(r=>r.release===release).sort((a,b)=>a.request_s-b.request_s||a.index-b.index).map(r=>{
        let helper=-1,start=r.request_s,end=start;
        if(r.service_s>0){
          helper=free.indexOf(Math.min(...free));start=Math.max(start,free[helper]);end=start+r.service_s;free[helper]=end;
        }
        const wait=start-r.request_s,total=r.task_s+wait;
        return {...r,helper,assist_start_s:start,assist_end_s:end,wait_s:wait,downtime_s:end-r.request_s,total_s:total};
      });
      const successes=jobs.filter(r=>r.completed===1),intervals=new Map();
      let labor=0,wait=0;
      for(const r of jobs){labor+=r.service_s;wait+=r.wait_s;if(r.service_s){if(!intervals.has(r.robot))intervals.set(r.robot,[]);intervals.get(r.robot).push([r.request_s,r.assist_end_s])}}
      const downtime=[...intervals.values()].reduce((a,v)=>a+unionLength(v),0);
      const taskDowntime=jobs.reduce((a,r)=>a+r.downtime_s,0);
      const stats={count:jobs.length,success:successes.length,failed:jobs.length-successes.length,completion_rate:successes.length/jobs.length,downtime_s:downtime,task_downtime_s:taskDowntime,wait_s:wait,labor_s:labor,human_s_per_success:successes.length?labor/successes.length:null,p95_s:p95(jobs.map(r=>r.total_s)),p95_success_s:p95(successes.map(r=>r.total_s)),overlap:taskDowntime>downtime+1e-7};
      return {release,jobs,stats};
    });
  }
  function encode(rows,cols){const field=x=>{const s=String(x??'');return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s};return cols.join(',')+'\n'+rows.map(r=>cols.map(k=>field(r[k])).join(',')).join('\n')+'\n'}
  // Export neutral identifiers as input-preserving CSV. Prevent spreadsheet formula injection in identifier cells.
  const neutralize=s=>/^[\s]*[=+@\-]/.test(s)?"'"+s:s;
  function exportRuns(runs){return encode(runs.flatMap(run=>run.jobs.map(j=>({...j,release:neutralize(j.release),robot:neutralize(j.robot),operator:j.helper<0?'':j.helper+1}))),[...columns,'operator','assist_start_s','assist_end_s','wait_s','downtime_s','total_s'])}
  return {columns,parseCsv,fixture,simulate,encode,exportRuns,p95,unionLength};
});
