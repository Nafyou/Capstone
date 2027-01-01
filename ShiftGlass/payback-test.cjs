const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const p=require('./dist/payback.js');
const base=p.calc(p.defaults);assert(Math.abs(base.months-12.855189180975538)<1e-10);
const fixture={equipment:1000,setup:0,maintenance:100,wage:30,manual:10,supervision:2,success:100,rework:0,volume:100};
const reference={capital:1000,attempts:100,failures:0,manualCost:500,robotCost:200,delta:300,months:1000/300,manualHours:1000/60,robotHours:200/60,unitManual:5,unitRobot:2};for(const [key,k] of Object.entries(reference))assert(Math.abs(p.calc(fixture)[key]-k)<1e-10);
assert.equal(p.calc({...fixture,success:50,rework:5}).months,Infinity);
assert.equal(p.calc({...fixture,volume:0}).months,Infinity);
assert.equal(p.calc({...fixture,equipment:0}).months,0);
assert.equal(p.calc({...fixture,equipment:0,maintenance:10000}).months,Infinity);
assert.throws(()=>p.calc({...fixture,success:0}),RangeError);
assert.throws(()=>p.calc({...fixture,wage:NaN}),RangeError);
assert(p.sensitivity(fixture,'supervision')[0].months<p.sensitivity(fixture,'supervision')[2].months);
assert(p.sensitivity({...fixture,success:80},'success')[0].months>p.sensitivity({...fixture,success:80},'success')[2].months);
assert(p.sensitivity(fixture,'volume')[0].months>p.sensitivity(fixture,'volume')[2].months);
let n=0;
for(const s of [1,10,50,99,100])for(const q of [0,100,10000,1000000])for(const m of [0,1,120])for(const w of [0,30,300]){const r=p.calc({...fixture,success:s,volume:q,manual:m,wage:w});assert(!Number.isNaN(r.months));assert(r.attempts+1e-9>=q);assert(Number.isFinite(r.robotCost));n++;}
function el(){return {style:{},children:[],events:{},setAttribute(k,v){this[k]=v},removeAttribute(k){delete this[k]},append(...c){this.children.push(...c)},replaceChildren(){this.children=[]},addEventListener(k,f){this.events[k]=f;}};}
const ids={},doc={getElementById:id=>id.startsWith("n-")?ids.controls.children.map(c=>c.children[1]).find(c=>c.id===id):(ids[id]??=(el())),createElement:el};const win={document:doc};
const html=fs.readFileSync('dist/payback.html','utf8');assert(html.includes('<script src="payback.js"></script>'));assert(html.includes('href="index.html"'));
vm.runInNewContext(fs.readFileSync('dist/payback.js','utf8'),{window:win,Intl});
assert.equal(ids.months.textContent,'12.9');assert.equal(ids.controls.children.length,9);assert.equal(ids.sensitivity.children.length,3);assert(ids.chart.innerHTML.includes('<circle'));
 // actual input object is retained as DOM child by mock, not indexed
const input=ids.controls.children[6].children[1];input.value='1';input.events.input();assert.equal(ids.months.textContent,'∞');assert(!ids.chart.innerHTML.includes('<circle'));
input.value='0';input.events.input();assert.equal(input['aria-invalid'],'true');
input.events.blur();assert.equal(input.value,1);ids.reset.events.click();assert.equal(ids.months.textContent,'12.9');assert.equal(input.value,94);
console.log({fixtureMonths:base.months,gridCases:n,uiChanges:'success 94→1→invalid→reset, graph and sensitivity rendered'});
