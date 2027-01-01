const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const window={devicePixelRatio:2};
vm.runInNewContext(fs.readFileSync('dist/trace.js','utf8'),{window,Math});
const TC=window.TakeCheck,report=JSON.parse(fs.readFileSync('core/sample.json','utf8'));
let vertices=0,calls=0;let labels=[];const finite=(...a)=>{assert(a.every(Number.isFinite));vertices+=a.length};
const grad={addColorStop(){}}, ctx={setTransform:finite,clearRect:finite,fillRect:finite,beginPath(){},lineTo:finite,moveTo:finite,arc:finite,stroke(){},fill(){},fillText:(s,...a)=>{labels.push([s,...a]);finite(...a)},createRadialGradient(...a){finite(...a);return grad}};
function canvas(w,h){return {clientWidth:w,clientHeight:h,style:{},events:{},getContext:()=>ctx,setPointerCapture(){},addEventListener(n,f){this.events[n]=f;}};}
for(const item of report.queue){
 const m=TC.prepare(item,report);assert(m);assert.equal(m.rows[m.marker].frame,item.frame);
 for(const r of m.rows)assert(r.coords.every(x=>Number.isFinite(x)&&Math.abs(x)<=1));
 for(const [W,H] of [[375,270],[920,440]]){let c=canvas(W,H);
 for(const p of [-1,0,.1,.5,.9,1,2,NaN]){TC.draw(c,{item,progress:p,report});calls++;}
 c.events.pointerdown({clientX:12,clientY:15,pointerId:1});c.events.pointermove({clientX:200,clientY:55});c.events.pointerup();c.events.dblclick();calls+=2;
 assert.equal(c.width,2*W);
 }}
const stress={frame:1,trace:[{frame:0,action:[0,-Number.MAX_VALUE,5,2]},{frame:1,action:[0,Number.MAX_VALUE,5,3]}]};
const m=TC.prepare(stress,{});assert.deepEqual(Array.from(m.rows[0].coords),[0,-1,0,-1]);assert.deepEqual(Array.from(m.rows[1].coords),[0,1,0,1]);TC.draw(canvas(375,270),{item:stress,progress:.5});calls++;
for(const invalid of [null,{trace:[]},{trace:[{frame:0,action:[NaN]}]},{trace:[{frame:0,action:[0]},{frame:1,action:[1,2]}]}]){assert.equal(TC.prepare(invalid),null);TC.draw(canvas(375,270),{item:invalid});calls++;}
const t=TC.prepare({frame:1,trace:[{frame:0,action:[1,2]},{frame:2,action:[1,3]}]});
assert.deepEqual(Array.from(t.axes),['action[1]','frame (time)']);
assert(t.frameAxis); assert.equal(t.points[0][1],-1);assert.equal(t.points[1][1],1);
const c=canvas(375,380);c.parentElement={querySelector:s=>s==='.overlay'?{offsetTop:20,offsetHeight:105}:{offsetHeight:22}};
labels=[];TC.draw(c,{item:stress,report:{projection_kind:'state'},progress:.7});calls++;
assert(labels.some(([s,x,y])=>s.startsWith('STATE FEATURE SPACE')&&y>=133));assert(labels.every(([_,x,y])=>y>=133&&y<334));
labels=[];TC.draw(c,{item:null,report:{projection_kind:'state'}});calls++;assert(labels[0][0].includes('state trace'));
console.log({fixtureWindows:report.queue.length,calls,finiteCoordinates:vertices});
