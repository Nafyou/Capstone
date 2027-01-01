const assert=require('node:assert/strict');
const fs=require('node:fs'), vm=require('node:vm');
process.chdir(__dirname);
const html=fs.readFileSync('index.html','utf8');
const dom={};
function element(){
  return {style:{},parts:{},setAttribute(k,v){this[k]=v},querySelector(k){return this.parts[k]??=element()}};
}
for(const [,id] of html.matchAll(/id="(\w+)"/g))dom[id]=element();
for(let i=0;i<4;i++)dom['policy'+i]=element();
dom.pool.value=0;
let cb;
const ctx=vm.createContext({document:{getElementById:id=>dom[id]},performance:{now:()=>0},requestAnimationFrame:f=>{cb=f;return 1},cancelAnimationFrame:()=>{}});
for(const [,file] of html.matchAll(/<script src="([^"]+)"/g))vm.runInContext(fs.readFileSync(file,'utf8'),ctx);
const run=s=>vm.runInContext(s,ctx);
assert.equal(dom.time.textContent,'0.000 s');
dom.play.onclick();assert.equal(dom.time.textContent,'2.000 s');
dom.safe.onclick();assert.equal(dom.alarm.opacity,1);
assert.equal(dom.sampleGap.textContent,'2.328 m');
assert.equal(dom.exactGap.textContent,'−0.500 m');
assert.match(dom.explain.textContent,/0.823 to 1.177/);
for(let n=1;n<=12;n++)for(let cm=30;cm<=60;cm++){
  dom.rate.value=n;dom.rad.value=cm;dom.rad.oninput();
  const gap=Math.SQRT2*(n%2?2/n:0)-(cm/100+.2);
  assert(Math.abs(run('calculate('+n+','+cm+'/100).sampled')-gap)<1e-12);
}
dom.reset.onclick();dom.hit.onclick();dom.play.onclick();cb(3000);
assert.equal(dom.time.textContent,'2.000 s');
assert.equal(dom.play.textContent,'Play');
dom.policy0.onclick();
assert.equal(run('JSON.stringify(means)'),'[22.71875,6.40625,4.4375,4.03125]');
for(let i=1;i<=32;i++){
  dom.pool.value=i;dom.pool.oninput();
  assert(dom.policy0.parts.strong.textContent>dom.policy1.parts.strong.textContent);
}
if(fs.existsSync('../CrowdProbe/results.json')){
 const r=require('../CrowdProbe/results.json');
 assert.equal(run('JSON.stringify(trials)'),JSON.stringify(r.trials.map(t=>['physics','adaptive','uniform','fixed'].map(k=>t[k].contacts))));
}
if(fs.existsSync('../FrameCheck/examples/crossing.csv')){
 const data=fs.readFileSync('../FrameCheck/examples/crossing.csv','utf8').trim().split('\n').slice(1).map(l=>l.split(',')).filter(([t,a])=>t<=2&&a!='guest').map(([t,a,...p])=>[+t,a,...p.map(Number)]);
 assert.equal(run('JSON.stringify(crossing)'),JSON.stringify(data));
}
console.log('Passed: replay, decisions, reset, 372 parameter pairs, means and 32 pools.');
