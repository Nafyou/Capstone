/* TakeCheck: actual action-vector projection. No robot pose inference. */
(function(){
'use strict';
const states=new WeakMap();
const clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
const colors=['#74f5e1','#7dbaff','#c8a5ff','#ff75b9','#ffd18a','#80d9fd','#a6edac'];
function prepare(item,report={}){
  const src=item?.trace;
  if(!Array.isArray(src)||src.length===0)return null;
  const rows=src.filter(r=>Number.isFinite(r.frame)&&Array.isArray(r.action)&&r.action.length>0&&r.action.every(Number.isFinite));
  if(rows.length!==src.length||rows.some(r=>r.action.length!==rows[0].action.length))return null;
  const n=rows[0].action.length;
  if(n>256)return null; // bounded diagnostic chart
  const lo=Array(n).fill(Infinity),hi=Array(n).fill(-Infinity);
  for(const r of rows)for(let i=0;i<n;i++){lo[i]=Math.min(lo[i],r.action[i]);hi[i]=Math.max(hi[i],r.action[i]);}
  const dim=Array.from({length:n},(_,i)=>({name:report.action_names?.[i]||(report.projection_kind==='state'?'state':'action')+'['+i+']',unit:report.action_units?.[i]||'',lo:lo[i],hi:hi[i]}));
  const normalized=rows.map(r=>({...r,coords:r.action.map((x,i)=>{
    const scale=Math.max(Math.abs(lo[i]),Math.abs(hi[i]),1e-300);
    const a=lo[i]/scale,b=hi[i]/scale;
    return b===a?0:clamp(2*((x/scale-a)/(b-a))-1,-1,1);
  })}));
  const marker=rows.reduce((best,r,i)=>Math.abs(r.frame-item.frame)<Math.abs(rows[best].frame-item.frame)?i:best,0);
  const varying=dim.flatMap((d,i)=>d.lo!==d.hi?[i]:[]).slice(0,3);
  const first=rows[0].frame,last=rows[rows.length-1].frame;
  const frameAxis=varying.length<3&&last!==first;
  const axes=varying.map(i=>dim[i].name);
  if(frameAxis)axes.push('frame (time)');
  const points=normalized.map(r=>{
    const point=varying.map(i=>r.coords[i]);
    if(frameAxis){const scale=Math.max(Math.abs(first),Math.abs(last),1);point.push(clamp(2*((r.frame/scale-first/scale)/(last/scale-first/scale))-1,-1,1));}
    while(point.length<3)point.push(0);
    return point;
  });
  return {rows:normalized,dim,marker,axes,points,frameAxis};
}
function draw(canvas,opts){
  let s=states.get(canvas);if(!s){s={yaw:-.64,pitch:.62,drag:null};states.set(canvas,s);canvas.style.touchAction='none';
  canvas.addEventListener('pointerdown',e=>{s.drag=[e.clientX,e.clientY];canvas.setPointerCapture?.(e.pointerId);});
  canvas.addEventListener('pointermove',e=>{if(s.drag){s.yaw+=.009*(e.clientX-s.drag[0]);s.pitch=clamp(s.pitch+.009*(e.clientY-s.drag[1]),-.7,1.25);s.drag=[e.clientX,e.clientY];draw(canvas,s.opts);}});
  ['pointerup','pointercancel','lostpointercapture'].forEach(t=>canvas.addEventListener(t,()=>s.drag=null));
  canvas.addEventListener('dblclick',()=>{s.yaw=-.64;s.pitch=.62;draw(canvas,s.opts);});}
  s.opts=opts;
  const W=canvas.clientWidth||canvas.width||640,H=canvas.clientHeight||canvas.height||340,dpr=Math.min(window.devicePixelRatio||1,2);
  if(canvas.width!==Math.round(W*dpr)||canvas.height!==Math.round(H*dpr)){canvas.width=Math.round(W*dpr);canvas.height=Math.round(H*dpr);}
  const g=canvas.getContext('2d');g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,W,H);
  const text=(str,x,y,c='#a6b6cf',size=10)=>{g.fillStyle=c;g.font='500 '+size+'px system-ui';g.textAlign='left';g.textBaseline='top';g.fillText(str,x,y)};
  const kind=opts.report?.projection_kind==='state'?'state':'action';
  const overlay=canvas.parentElement?.querySelector?.('.overlay');
  const caption=canvas.parentElement?.querySelector?.('.world-caption');
  const top=overlay?Math.min(H*.40,overlay.offsetTop+overlay.offsetHeight+8):26;
  const bottom=caption?Math.min(H*.22,caption.offsetHeight+24):9;
  const available=Math.max(50,H-top-bottom);
  const model=prepare(opts.item,opts.report);
  if(!model){text('No valid '+kind+' trace — projection unavailable.',12,top);return;}
  const {rows,dim,marker,points}=model;
  const progress=Number.isFinite(opts.progress)?clamp(opts.progress,0,1):marker/Math.max(1,rows.length-1);
  const current=Math.round(progress*(rows.length-1));
  const H3=available*.67, scale=Math.min(W*.29,H3*.34);
  const co=Math.cos(s.yaw),si=Math.sin(s.yaw),cp=Math.cos(s.pitch),sp=Math.sin(s.pitch);
  function proj([x=0,y=0,z=0]){
    const d=x*si+z*co;return[W*.5+scale*(x*co-z*si),top+H3*.56+scale*(d*sp-y*cp)];
  }
  function poly(pts,c,width=1){if(!pts.length)return;g.beginPath();pts.forEach((p,i)=>i?g.lineTo(...p):g.moveTo(...p));g.lineCap='round';g.lineJoin='round';g.strokeStyle=c;g.lineWidth=width;g.stroke();}
  function dot(point,r,c){g.beginPath();g.arc(...point,r,0,Math.PI*2);g.fillStyle=c;g.fill();}
  const gradient=g.createRadialGradient(W*.5,top+H3*.52,3,W*.5,top+H3*.52,Math.min(W,H3)*.67);
  gradient.addColorStop(0,'rgba(47,87,157,.20)');gradient.addColorStop(1,'rgba(8,13,24,0)');
  g.fillStyle=gradient;g.fillRect(0,top,W,H3);
  const origin=proj([-1,-1,-1]);
  for(let k=0;k<=4;k++){
    let a=-1+k*.5;
    poly([proj([a,-1,-1]),proj([a,-1,1])],'rgba(114,173,250,.12)');
    poly([proj([-1,-1,a]),proj([1,-1,a])],'rgba(114,173,250,.12)');
  }
  const axes=[[1,-1,-1],[-1,1,-1],[-1,-1,1]];
  axes.forEach((axis,i)=>{
    if(i>=model.axes.length)return;
    poly([origin,proj(axis)],colors[i]);
    const pt=proj(axis), label=''+model.axes[i].slice(0,17);
    text(label,clamp(pt[0]+3,5,W-90),clamp(pt[1]-3,top+12,top+H3-13),colors[i],9);
  });
  const pts=points.map(proj);
  const flag=opts.item.kind==='flag';
  poly(pts,'rgba(100,164,255,.09)',9);
  poly(pts,'rgba(156,198,255,.62)',1.9);
  pts.forEach((p,i)=>{if(i%Math.max(1,Math.ceil(pts.length/80))===0) dot(p,1.7,'rgba(184,211,255,.68)')});
  const played=pts.slice(0,current+1);
  for(let i=1;i<played.length;i++){const c=colors[Math.min(3,Math.floor(4*i/Math.max(1,pts.length)))];poly([played[i-1],played[i]],c,2.5);}
  poly(played,'rgba(109,207,255,.16)',7);
  dot(pts[marker],7,flag?'rgba(255,100,167,.22)':'rgba(120,245,220,.22)');
  dot(pts[marker],3.5,flag?'#ff75b9':'#74f5e1');
  dot(pts[current],4,'#fff');dot(pts[current],9,'rgba(190,225,255,.10)');
  text(kind.toUpperCase()+' FEATURE SPACE'+(model.frameAxis?' · '+model.axes.length+' AXES incl. TIME':''),10,top,'#dceaff',10);
  text('Window-normalized · not robot position · drag to orbit',10,top+13,'#91a6c6',9);
  text('Frame '+rows[current].frame.toString()+' / marker '+rows[marker].frame.toString(),10,top+H3-15,'#c4dbf8',10);
  // Every action channel gets its own line, normalized independently; actual range is in text.
  const Y=top+H3+1,plotX=Math.min(110,W*.31),plotW=Math.max(10,W-plotX-8);
  const rowH=Math.max(9,(H-bottom-Y-12)/dim.length);
  if(rowH<11&&dim.length>10){ // avoid pretending an illegible plot displays all channels
    text('Many channels — inspect the report for all raw values.',10,Y,'#ffdb9c',10);
  }
  const vis=Math.max(0,Math.min(dim.length,Math.floor((H-bottom-Y-2)/Math.max(11,rowH))));
  const fmt=n=>Number(n.toPrecision(3)).toString();
  for(let j=0;j<vis;j++){
    const y=Y+rowH*j+9;const mid=y+rowH*.35,amp=Math.max(2,rowH*.27),span=Math.max(1,rows.length-1);
    const xy=rows.map((r,i)=>[plotX+plotW*i/span,mid-r.coords[j]*amp]);
    const name=dim[j].name, unit=dim[j].unit;
    text((name.slice(0,11)+' '+fmt(rows[current].action[j])+unit).slice(0,19),8,y+1,colors[j%colors.length],9);
    poly([[plotX,mid],[W-8,mid]],'rgba(132,153,199,.15)');
    poly(xy,colors[j%colors.length],1.3);
    dot(xy[marker],2.1,flag?'#ff75b9':'#74f5e1');dot(xy[current],2.2,'#fff');
  }
}
window.TakeCheck={draw,prepare};
})();
