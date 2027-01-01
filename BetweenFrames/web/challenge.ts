// A separate 200ms maneuver game. No external services; seeded tests pass deterministic draws.
function lookup(id:string){return document.getElementById(id)!}
function range(id:string){return lookup(id) as HTMLInputElement}
function show(id:string,on:boolean){lookup(id).hidden=!on}
type World={hint:number,center:number,model:0|1}
function createWorld(slipped:boolean,rng=Math.random):World {
 const hint=300+40*Math.floor(rng()*11)
 const errors=slipped?[-180,-160,-140,140,160,180]:[-40,-20,0,20,40]
 return {hint,center:hint+errors[Math.floor(rng()*errors.length)],model:rng()<.5?0:1}
}
function progress(w:World,t:number){return Math.max(0,Math.min(1,(t-w.center+100)/200))}
function observe(w:World,t:number){
 const u=progress(w,t)
 // Observed normalized displacement of one adjacent pair, not hidden model or progress.
 const a=w.model?Math.cos(u*Math.PI/2):1-u,b=w.model?Math.sin(u*Math.PI/2):u
 const spacing=Math.hypot(a,b),eps=1e-10
 const fitsChord=Math.abs(a+b-1)<=eps,fitsArc=Math.abs(spacing-1)<=eps
 const identified=fitsChord!==fitsArc
 const inferred=identified?(fitsChord?'the straight path':'the rigid turn'):null
 const hit=spacing<.8-eps,tangent=Math.abs(spacing-.8)<=eps
 return {inferred,identified,hit,tangent,status:hit?'480 overlaps':tangent?'480 pairs touch':identified?'Model resolved':'Inconclusive'}
}
function drawPhoto(canvas:HTMLCanvasElement,u:number,k:number){
 const n=Math.round(canvas.clientWidth*Math.min(3,devicePixelRatio));if(!n)return
 canvas.width=canvas.height=n
 const ctx=canvas.getContext('2d')!,scale=n/24
 const a=k?Math.cos(u*Math.PI/2):1-u,b=k?Math.sin(u*Math.PI/2):u
 const overlap=Math.hypot(a,b)<=.8
 ctx.setTransform(scale,0,0,scale,n/2,n/2)
 for(let j=0;j<16;j++)for(let i=0;i<16;i++){
  const x=i-7.5,y=j-7.5
  ctx.fillStyle=(i===0&&j===0)?'white':overlap?'#ff704e':'hsl('+(271-(i+j*.37)*6.6)+' 95% 70%)'
  ctx.beginPath();ctx.arc(a*x-b*y,b*x+a*y,.4,0,Math.PI*2);ctx.fill()
 }
}
let world=createWorld(false),slipped=false,locked=false,rounds=0,identified=0,found=0,revealedAt=500
const when=range('when')
function photos(){
 if(lookup('challengepanel').hidden)return
 drawPhoto(lookup('startphoto') as HTMLCanvasElement,0,0)
 drawPhoto(lookup('endphoto') as HTMLCanvasElement,1,0)
 if(locked)drawPhoto(lookup('extra') as HTMLCanvasElement,progress(world,revealedAt),world.model)
}
function round(){
 world=createWorld(slipped);locked=false
 when.value='500';when.disabled=false;lookup('chosen').textContent='500 ms'
 lookup('hint').textContent='Scheduler predicts midpoint ≈ '+world.hint+' ms. '+(slipped?'Timing signal may be badly wrong.':'Timing signal is within ±40 ms.')
 lookup('hintmark').style.opacity=slipped?'.35':'1'
 lookup('hintmark').style.left=(world.hint-40)/10+'%'
 lookup('hintmark').style.width='8%'
 show('actualmark',false);show('question',true);show('extra',false)
 lookup('photostamp').textContent='YOUR FRAME'
 show('reveal',false);show('take',true);photos()
}
when.oninput=()=>{lookup('chosen').textContent=when.value+' ms'}
lookup('take').onclick=()=>{
 if(locked)return
 locked=true;revealedAt=Number(when.value);when.disabled=true
 const obs=observe(world,revealedAt)
 rounds++;identified+=Number(obs.identified);found+=Number(obs.hit)
 lookup('score').textContent=identified+' / '+rounds+' identified · '+found+' caught'
 show('question',false);show('extra',true);show('take',false);show('reveal',true)
 lookup('photostamp').textContent=revealedAt+' ms · YOUR FRAME'
 const outcome=lookup('outcome');outcome.textContent=obs.hit?'480 overlapping pairs. You caught them.':obs.identified?'You resolved the model.':'The frame is ambiguous.'
 outcome.classList.toggle('hit',obs.hit)
 lookup('explain').textContent=(obs.identified?'Within these two exact models, the frame distinguishes '+obs.inferred+'.':'This photo fits both candidate paths. There isn’t enough geometry to tell.')+' The true midpoint was '+world.center+' ms.'
 lookup('actualmark').style.left=(world.center-100)/10+'%';lookup('actualmark').style.width='20%';show('actualmark',true)
 lookup('you').textContent=obs.status
 lookup('midbaseline').textContent=observe(world,500).status
 lookup('hintbaseline').textContent=observe(world,world.hint).status
 photos()
}
lookup('again').onclick=round
lookup('slip').onclick=()=>{
 slipped=!slipped
 lookup('slip').textContent='Slipped hint: '+(slipped?'on':'off')
 lookup('slip').setAttribute('aria-pressed',String(slipped));round()
}
lookup('challengetab').onclick=()=>{
 show('replaypanel',false);show('challengepanel',true)
 lookup('replaytab').setAttribute('aria-pressed','false');lookup('challengetab').setAttribute('aria-pressed','true')
 toggle(false);photos()
}
lookup('replaytab').onclick=()=>{
 show('challengepanel',false);show('replaypanel',true)
 lookup('challengetab').setAttribute('aria-pressed','false');lookup('replaytab').setAttribute('aria-pressed','true')
 render()
}
window.addEventListener('resize',photos);round()
