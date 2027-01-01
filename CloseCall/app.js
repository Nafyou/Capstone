'use strict';
const by=id=>document.getElementById(id);
const scrub=by('scrub'),rate=by('rate'),rad=by('rad'),play=by('play');
let revealed=false, frame=null;
const [robot,walker,endR,endW]=crossing;
const x=t=>robot[2]+(endR[2]-robot[2])*t/2;
const y=t=>walker[3]+(endW[3]-walker[3])*t/2;
const fmt=v=>v.toFixed(3).replace('-','−');
function calculate(n,r) {
  const reach=r+walker[4], half=reach/Math.sqrt(8);
  const times=Array.from({length:n+1},(_,i)=>2*i/n);
  const sampled=Math.min(...times.map(t=>Math.hypot(x(t),y(t))-reach));
  return {times,sampled,exact:-reach,start:1-half,end:1+half};
}
function draw(){
  const t=+scrub.value/1000;
  by('robot').setAttribute('transform','translate('+(270+88*x(t))+' 270)');
  by('walker').setAttribute('transform','translate(270 '+(270-88*y(t))+')');
  const touching=Math.hypot(x(t),y(t))<=+rad.value/100+walker[4];
  const sampled=Math.abs(t*rate.value/2-Math.round(t*rate.value/2))<0.00026*(+rate.value);
  by('alarm').setAttribute('opacity',touching?1:0);
  by('time').textContent=fmt(t)+' s';
  by('state').textContent=(touching?'CONTACT · ':'')+(sampled?'SNAPSHOT':'BETWEEN');
  if(!revealed)play.textContent=t?'First frame':'Next frame';
}
function update(){
  const n=+rate.value,r=+rad.value/100;
  const {times,sampled,exact,start,end}=calculate(n,r);
  by('hz').textContent=(n/2)+' Hz · '+times.length+' frames';
  by('size').textContent=r.toFixed(2)+' m';
  by('radius').setAttribute('r',r*88);
  by('alarm').setAttribute('r',r*88+10);
  by('samples').innerHTML=times.map(t=>'<circle cx="'+(270+88*x(t))+'" cy="270" r="'+r*88+'" stroke="#c3fb73"/><circle cx="270" cy="'+(270-88*y(t))+'" r="17.6" stroke="#ff985e"/>').join('');
  by('samples').setAttribute('fill','none');
  by('samples').setAttribute('opacity','.66');
  by('samples').setAttribute('stroke-dasharray','4 3');
  by('ticks').innerHTML=times.map(t=>'<i style="left:'+t*50+'%"></i>').join('');
  by('sampleGap').textContent=fmt(sampled)+' m';
  by('exactGap').textContent=fmt(exact)+' m';
  by('explain').textContent='The discs touch from '+fmt(start)+' to '+fmt(end)+' s. '+(sampled>0?'Every snapshot misses it.':'At least one snapshot catches it.')+' Both centers meet at 1 s.';
  draw();
}
function pause(){
  if(frame!==null)cancelAnimationFrame(frame);
  frame=null;play.textContent='Play';
}
play.onclick=()=>{
  if(!revealed){scrub.value=+scrub.value?0:2000;draw();return}
  if(frame!==null){pause();return}
  const offset=+scrub.value===2000?0:+scrub.value;
  const start=performance.now();
  play.textContent='Pause';
  function tick(now){
    scrub.value=Math.min(2000,Math.round(offset+(now-start)/3));
    draw();
    if(+scrub.value>=2000)pause();else frame=requestAnimationFrame(tick);
  }
  frame=requestAnimationFrame(tick);
};
function reveal(hit){
  revealed=true;by('vote').hidden=true;by('answer').hidden=false;
  by('result').textContent=hit?'You caught it.':'The snapshots fooled you.';
  scrub.step=1;pause();scrub.value=1000;update();
}
by('safe').onclick=()=>reveal(false);
by('hit').onclick=()=>reveal(true);
by('center').onclick=()=>{pause();scrub.value=1000;draw()};
by('reset').onclick=()=>{
  pause();revealed=false;by('vote').hidden=false;by('answer').hidden=true;
  rate.value=1;rad.value=30;scrub.step=2000;scrub.value=0;update();
};
scrub.oninput=()=>{pause();draw()};
rate.oninput=rad.oninput=update;
by('reset').onclick();
const names=['Braking estimate','Adaptive search','Random draw','Spread out'];
const hints=['Start where stopping looks hard','Learn from previous close calls','Give every scene an equal chance','Cover different conditions first'];
const means=names.map((_,i)=>trials.reduce((s,row)=>s+row[i],0)/trials.length);
let chosen;
function showBudget(){
  const idx=+by('pool').value, vals=idx?trials[idx-1]:means;
  by('seed').textContent=idx?'Pool '+idx+' / 32':'All 32 pools';
  names.forEach((name,i)=>{
    const el=by('policy'+i);
    el.setAttribute('aria-pressed',chosen===i);
    el.querySelector('strong').textContent=idx?vals[i]:vals[i].toFixed(2);
    el.querySelector('u').style.width=vals[i]/24*100+'%';
  });
  by('headline').textContent=chosen===0?'You picked the winner.':'Braking beat '+names[chosen].toLowerCase()+'.';
  by('observed').textContent='Out of 24 tests, the braking rule found '+(idx?vals[0]:vals[0].toFixed(2))+' contact cases '+(idx?'in this pool':'on average')+', compared with '+(idx?vals[1]:vals[1].toFixed(2))+' for adaptive search.';
}
by('choices').innerHTML=names.map((name,i)=>'<button id="policy'+i+'"><u></u><strong></strong>'+name+'<span>'+hints[i]+'</span></button>').join('');
names.forEach((_,i)=>by('policy'+i).onclick=()=>{
  chosen=i;by('findings').hidden=false;showBudget();
});
by('pool').oninput=showBudget;
