// Build with Node 24: node build.mjs
const get=(id       )=>document.getElementById(id) 
const time=get('time')                    
const bend=get('bend')                    
const presets=Array.from(document.querySelectorAll                   ('[data-bend]'))
const canvases=Array.from(document.querySelectorAll('canvas'))
const rates=Array.from(document.querySelectorAll                   ('[data-rate]'))
const agents=Array.from({length:256},(_,i)=>({
 x:i%16-7.5,y:Math.floor(i/16)-7.5,
 color:'hsl('+(271-((i%16)+Math.floor(i/16)*.37)*6.6)+' 95% 70%)'
}))
function pose(t       ,kind       ){
 const theta=t*Math.PI/2
 return [(1-kind)*(1-t)+kind*Math.cos(theta),(1-kind)*t+kind*Math.sin(theta)]
}
// All positions transform by one scaled rotation. Only the 480
// unit-spaced pairs can touch, since diagonal spacing never falls below 1.
function contacts(t       ,kind       ){
 return Math.hypot(...pose(t,kind))<=.8 ? 480:0
}
function draw(c                  ,t       ,kind       ){
 const size=Math.round(c.clientWidth*Math.min(3,devicePixelRatio))
 if(!size)return
 if(c.width!==size)c.width=c.height=size
 const ctx=c.getContext('2d') ,u=size/24
 const hit=contacts(t,kind)>0
 ctx.setTransform(u,0,0,u,size/2,size/2)
 ctx.clearRect(-12,-12,24,24)
 ctx.strokeStyle='#334252';ctx.lineWidth=.08;ctx.beginPath()
 for(let i=0;i<120;i++){
  const a=i*Math.PI/60,x=Math.cos(a),y=Math.sin(a),r=i%5?11.52:11.28
  ctx.moveTo(r*x,r*y);ctx.lineTo(11.75*x,11.75*y)
 }
 ctx.stroke()
 const [a,b]=pose(t,kind)
 const path=Array.from({length:25},(_,i)=>pose(i*t/24,kind))
 for(const [i,p] of agents.entries()){
  if(Math.max(Math.abs(p.x),Math.abs(p.y))!==7.5)continue
  ctx.globalAlpha=i===0?1:.3
  ctx.strokeStyle=i===0?'white':p.color;ctx.lineWidth=i===0?.18:.085
  ctx.beginPath()
  for(const [m,n] of path)ctx.lineTo(m*p.x-n*p.y,m*p.y+n*p.x)
  ctx.stroke()
 }
 ctx.globalAlpha=1
 agents.forEach(({x,y,color},i)=>{
  const X=a*x-b*y,Y=b*x+a*y
  ctx.fillStyle=ctx.strokeStyle=i===0?'white':hit?'#ff633c':color
  ctx.lineWidth=.075
  ctx.beginPath();ctx.arc(X,Y,.3625,0,Math.PI*2)
  ctx.globalAlpha=.27;ctx.fill();ctx.globalAlpha=1;ctx.stroke()
  ctx.beginPath();ctx.arc(X,Y,i===0?.36:.207,0,Math.PI*2);ctx.fill()
 })
}
let hz=1,ms=500,active=!matchMedia('(prefers-reduced-motion: reduce)').matches
let phase=ms,prev=performance.now()
const left=()=>Number(bend.value)/100
function render(){
 const t=ms/1000, n=contacts(t,left())
 draw(canvases[0],t,left());draw(canvases[1],t,1)
 get('linear').classList.toggle('hot',n>0)
 get('pairs').textContent=String(n)
 get('stamp').textContent=ms+' ms';time.value=String(ms)
}
function sample(){
 const b=left()
 get('value').textContent=bend.value+'%'
 presets.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.bend===bend.value)))
 get('mode').textContent=b===0?'Straight paths':b===1?'Rigid turn':'Bent paths'
 // Bisect on [0,.5] to locate the first contact. Time symmetry gives the last.
 let lo=0,hi=.5
 for(let i=0;i<20;i++){
  const mid=(lo+hi)/2
  if(contacts(mid,b))hi=mid
  else lo=mid
 }
 get('band').style.background=contacts(.5,b)?'linear-gradient(to right,#2d625d '+(100*hi)+'%,#f16646 '+(100*hi)+'% '+(100-100*hi)+'%,#2d625d '+(100-100*hi)+'%)':'#2d625d'
 const ticks=Array.from({length:hz+1},(_,i)=>i/hz)
 get('marks').replaceChildren(...ticks.map(t=>{
  const bar=document.createElement('i');bar.style.left=(100*t)+'%';return bar
 }))
 rates.forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.rate)===hz)))
 const count=ticks.filter(t=>contacts(t,left())).length
 const gap=Math.hypot(...pose(.5,b)).toFixed(4)
 get('verdict').innerHTML=b>=.31&&b<=.32?
  'Min. spacing: '+gap+' vs 0.8 diameter. '+(b===.31?'<b>480 pairs touch.</b> Try 32%.':'No contact. Try 31%.')+' '+count+' of '+ticks.length+' samples show contact.':
  !contacts(.5,b)?'No contact on either path. Try 31% bend to find the tipping point.':count?
 '<b>'+count+' of '+ticks.length+' samples</b> show contact on the left. None on the right.':
 'Both logs look identical. <b>480 pairs</b> touch between samples. Try 2 Hz.'
 render()
}
function toggle(on        ){
 active=on;prev=performance.now()
 get('play').setAttribute('aria-label',active?'Pause':'Play')
 get('play').querySelector('path') .setAttribute('d',active?'M4 3h4v14H4zM12 3h4v14h-4z':'M5 2L18 10L5 18Z')
}
function frame(now       ){
 if(active){
  phase=(phase+Math.min(100,Math.max(0,now-prev))/4)%2400
  ms=Math.min(1000,Math.max(0,Math.round(phase<=1100?phase:2200-phase)))
  render()
 }
 prev=now;requestAnimationFrame(frame)
}
time.oninput=()=>{toggle(false);phase=ms=Number(time.value);render()}
get('play').onclick=()=>toggle(!active)
bend.oninput=sample
presets.forEach(btn=>btn.onclick=()=>{
 toggle(false);phase=ms=500;bend.value=btn.dataset.bend ;sample()
})
rates.forEach(b=>b.onclick=()=>{hz=Number(b.dataset.rate);sample()})
window.addEventListener('resize',render)
toggle(active);sample();requestAnimationFrame(frame)
