/* Transparent, simple undiscounted cost parity. No company measurements. */
(function(root){
'use strict';
const fields=[
 ['equipment','Robot equipment purchase, USD','◇','$',22000,0,1000000,1000],
 ['setup','One-time integration and setup, USD','⚙','$',8000,0,1000000,500],
 ['maintenance','Recurring monthly maintenance, USD','⌁','$',350,0,100000,50],
 ['wage','Loaded labor cost, USD per hour','◉','$/h',28,0,300,1],
 ['manual','Manual labor minutes per good task','✋','m',4,0,120,.1],
 ['supervision','Robot supervision minutes per attempt','◫','m',.8,0,120,.1],
 ['success','Robot successful attempts (percent)','✓','%',94,1,100,1],
 ['rework','Extra cost per failed robot attempt, USD','↻','$',2,0,1000,.1],
 ['volume','Required good tasks per month','▦','/mo',2000,0,1000000,100]
];
const defaults=Object.fromEntries(fields.map(f=>[f[0],f[4]]));
function calc(v){
 for(const [key,, , , ,lo,hi] of fields) if(typeof v[key]!=='number'||!Number.isFinite(v[key])||v[key]<lo||v[key]>hi)throw RangeError('Invalid '+key);
 const capital=v.equipment+v.setup,planned=v.volume,attempts=planned/(v.success/100),failures=attempts-planned;
 const manualCost=planned*v.manual/60*v.wage;
 const robotCost=v.maintenance+attempts*v.supervision/60*v.wage+failures*v.rework;
 const delta=manualCost-robotCost;
 const months=capital===0&&delta>=0?0:delta>0?capital/delta:Infinity;
 return {capital,attempts,failures,manualCost,robotCost,delta,months,manualHours:planned*v.manual/60,robotHours:attempts*v.supervision/60,unitManual:planned?manualCost/planned:null,unitRobot:planned?robotCost/planned:null};
}
function sensitivity(v,key){const f=fields.find(f=>f[0]===key);if(!f)throw Error('unknown sensitivity');
 return [.8,1,1.2].map(k=>{const n=Math.max(f[5],Math.min(f[6],v[key]*k));return {value:n,months:calc({...v,[key]:n}).months};});}
const api={calc,sensitivity,defaults,fields};
if(typeof module==='object'&&module.exports){module.exports=api;return;}
root.Payback=api;
if(!root.document)return;
const d=root.document,$=id=>d.getElementById(id);const values={...defaults};
const money=x=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}).format(x);
const short=x=>Math.abs(x)>=1e6?'$'+(x/1e6).toFixed(1)+'m':Math.abs(x)>=1000?'$'+(x/1000).toFixed(1)+'k':money(x);
const months=n=>Number.isFinite(n)?n>9999?'>9999':n.toFixed(1):'∞';
for(const [key,label,icon,unit,def,min,max,step] of fields){
 const card=d.createElement('div');card.className='control';
 const glyph=d.createElement('label');glyph.className='glyph';glyph.htmlFor='n-'+key;glyph.title=label;glyph.setAttribute('aria-label',label);glyph.textContent=icon;
 const number=d.createElement('input');number.type='number';number.id='n-'+key;number.min=min;number.max=max;number.step=step;number.value=def;number.setAttribute('aria-label',label);number.title=label;
 const suffix=d.createElement('span');suffix.textContent=unit;suffix.className='unit';
 card.append(glyph,number,suffix);$('controls').append(card);
 number.addEventListener('input',()=>{if(number.value!==''){const n=Number(number.value);if(Number.isFinite(n)&&n>=min&&n<=max){values[key]=n;number.removeAttribute('aria-invalid');render();}else number.setAttribute('aria-invalid','true');}});
 number.addEventListener('blur',()=>{number.value=values[key];number.removeAttribute('aria-invalid');});
}
$('reset').addEventListener('click',()=>{Object.assign(values,defaults);for(const [key] of fields)$('n-'+key).value=values[key];render();});
function render(){
 const r=calc(values);
 $('months').textContent=months(r.months);
 $('monthly').textContent=(r.delta>=0?'+':'−')+money(Math.abs(r.delta));
 $('monthly').style.color=r.delta>=0?'var(--mint)':'var(--pink)';
 $('hours').textContent=(r.manualHours-r.robotHours).toFixed(1)+' h';
 $('manual').textContent=money(r.manualCost);
 $('robot').textContent=money(r.robotCost);
 $('manual').title='Manual monthly operating cost';
 $('robot').title='Robot monthly operating cost (excludes upfront)';
 let horizon=Number.isFinite(r.months)?Math.max(12,Math.min(120,Math.ceil(r.months*1.3/12)*12)):36;
 const ymax=Math.max(1,r.manualCost*horizon,r.capital+r.robotCost*horizon)*1.08;
 const x=t=>54+280*t/horizon,y=v=>177-150*v/ymax;
 const s=$('chart');
 const grid=[0,.25,.5,.75,1].map(f=>'<path d="M54 '+y(ymax*f)+'H334" stroke="#33404f" stroke-opacity=".36"/><text x="47" y="'+(y(ymax*f)+3)+'" text-anchor="end">'+short(ymax*f)+'</text>').join('');
 const xt=[0,.25,.5,.75,1].map(f=>'<text x="'+x(horizon*f)+'" y="195" text-anchor="middle">'+(horizon*f).toFixed(0)+'</text>').join('');
 let dot='';
 if(Number.isFinite(r.months)&&r.months<=horizon){const X=x(r.months),Y=y(r.months*r.manualCost);dot='<path d="M'+X+' '+Y+'V177" stroke="#aef9e9" stroke-dasharray="4 4" opacity=".5"/><circle cx="'+X+'" cy="'+Y+'" r="9" fill="#8de8d633"/><circle cx="'+X+'" cy="'+Y+'" r="3.7" fill="#e8fff7"/>';}
 s.innerHTML='<defs><linearGradient id="costShade" x2="0" y2="1"><stop stop-color="#70edc7" stop-opacity=".12"/><stop offset="1" stop-color="#70edc7" stop-opacity="0"/></linearGradient></defs>'+grid+xt+'<path d="M54 177 L334 '+y(r.manualCost*horizon)+' L334 177Z" fill="url(#costShade)"/><path d="M54 177 L334 '+y(r.manualCost*horizon)+'" stroke="#efb4fd" stroke-width="5.5" opacity=".12"/><path d="M54 '+y(r.capital)+' L334 '+y(r.capital+r.robotCost*horizon)+'" stroke="#71f3d0" stroke-width="7" opacity=".14"/><path d="M54 177 L334 '+y(r.manualCost*horizon)+'" stroke="#efb4fd" stroke-width="1.9"/><path d="M54 '+y(r.capital)+' L334 '+y(r.capital+r.robotCost*horizon)+'" stroke="#71f3d0" stroke-width="2"/>'+dot;
 s.setAttribute('aria-label','Cumulative cost curves, in dollars over '+horizon+' months. Manual '+money(r.manualCost)+' per month, robot '+money(r.robotCost)+' per month plus '+money(r.capital)+' upfront. Payback '+months(r.months)+' months.');
 const pane=$('sensitivity');pane.replaceChildren();
 for(const [key,icon,title] of [['supervision','◫','Supervision minutes per attempt'],['success','✓','Successful attempt percent'],['volume','▦','Good tasks per month']]){
  const row=d.createElement('div');row.className='srow';row.title=title+' sensitivity: 80%, 100%, and 120% of current setting, capped at bounds';
  row.innerHTML='<span class="glyph" aria-label="'+title+'">'+icon+'</span>';
  for(const k of sensitivity(values,key)){const c=d.createElement('span');c.className='snum';c.textContent=months(k.months);c.title=title+' '+k.value.toFixed(1)+' → '+months(k.months)+' months';c.setAttribute('aria-label',c.title);row.append(c);}
  pane.append(row);
 }
}
render();
})(typeof window!=='undefined'?window:globalThis);
