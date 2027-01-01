import {readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {runInNewContext} from 'node:vm';
import {createRequire} from 'node:module';
const {calculate} = createRequire(import.meta.url)('../dist/tax.js');
const checkScript = readFileSync(new URL('../dist/check.js',import.meta.url),'utf8');
const browser = {atob};
runInNewContext(checkScript, browser);
const {agrees} = browser.FolioCheck;
const demo = {2022:'$120,000.0',2023:180000,2024:240000,2025:'240,000.00'};
const demoResult = calculate(demo);
assert.equal(agrees(demo,demoResult), true);
for(const delta of [{line24:21000.01},{rate:0.06},{status:'missing'}]) {
  assert.equal(agrees(demo,{...demoResult,...delta}), false);
}
assert.equal(agrees({...demo,2023:null},calculate({...demo,2023:0})),false);
for(const v of [null,'','  ',undefined,false,{},[],NaN,Infinity,'$','1.','2.235','1.9.1','1e6','12,00','  $1,999.99 ', '999999999.99','1,000,000,000']) {
  const row = {...demo,2023:v};
  assert.equal(agrees(row,calculate(row)),true);
}
for (const WebAssembly of [undefined, {Module:class {constructor(){throw new Error('blocked')}}}]) {
  const disabled = {atob, WebAssembly};
  runInNewContext(checkScript,disabled);
  assert.equal(disabled.FolioCheck.agrees(demo,demoResult),null);
}
const [, , wasmPath, rustPath] = process.argv;
const wasm = new WebAssembly.Module(readFileSync(wasmPath));
assert.deepEqual(WebAssembly.Module.imports(wasm), []);
const blood = new WebAssembly.Instance(wasm).exports;
const cases = new Map();
const add = (values) => cases.set(values.join(' '),values);
const seeds = [
  [[12000000,-1,24000000,24000000], '-1 -1'],
  [[12000000,0,24000000,24000000], '6 1440000'],
  [[12000000,18000000,24000000,24000000], '14 2100000'],
  [[1,1,1,4], '14 0'], [[2,2,2,26], '14 4'], [[0,1,2,25], '6 2'],
  [[0,-1,1,0], '-1 -1'], [[-1,-2,1,1], '-2 -2']
];
seeds.forEach(([xs])=>add(xs));
const max = 99999999999;
const edge = [-2,-1,0,1,2,3,4,25,26,max-1,max,max+1];
for (const a of edge) for (const b of edge) for (const c of edge) for (const d of edge) add([a,b,c,d]);
// Sweep every sixth-cent residue near the arithmetic floor and each
// rounding transition across the 50-cent period of 14% and 6%.
for (let n=0;n<=55;++n) for (let r=-12;r<=12;++r) {
  if (6*n+r>2) add([1,1,6*n+r-2,n]);
  add([3,7,25+r,n]);
  add([0,7,25+r,n]);
}
let state=6765;
const random=()=> {state=(Math.imul(1664525,state)+1013904223)>>>0;return state;};
for (let i=0;i<8192;++i) {
  const row=Array.from({length:4},()=> (random()*23+random()%23)%(max+1));
  if (i%3===0) row[i%4]=0;
  add(row);
}
const rust=execFileSync(rustPath,[],{input:[...cases.keys()].join('\n')+'\n',encoding:'utf8',maxBuffer:4096000}).trim().split('\n');
assert.equal(rust.length,cases.size);
const jsRun=xs=> {
  const obj=Object.fromEntries(xs.map((v,i)=>[2022+i,v===-1?null:(v/100).toFixed(2)]));
  const calculated = calculate(obj);
  assert.equal(agrees(obj,calculated), true, 'Embedded disagreement: '+xs);
  const {status,rate,line24} = calculated;
  if(status==='ready'){
    assert.ok(Number.isFinite(line24) && Number.isFinite(rate));
    return [Math.round(rate*100),Math.round(line24*100)].join(' ');
  }
  assert.equal(line24,null); assert.equal(rate,null);
  assert.ok(['invalid','missing'].includes(status));
  return status==='invalid'?'-2 -2':'-1 -1';
};
for (const [xs,out] of seeds) assert.equal(jsRun(xs),out);
const counts={invalid:0,missing:0,zeroBranch:0,positiveBranch:0};
const mutants={missingAsZero:0,priorZeroIgnored:0,earlyRound:0,truncateCents:0};
let idx=0;
for(const xs of cases.values()){
  const js=jsRun(xs);
  const args=xs.map(BigInt);
  const result=[blood.rate_percent(...args),blood.line24_cents(...args)].join(' ');
  assert.equal(js,result,'Blood '+xs);
  assert.equal(js,rust[idx++],'Rust '+xs);
  const [rate,cents]=js.split(' ').map(Number);
  counts[{'-2':'invalid','-1':'missing','6':'zeroBranch','14':'positiveBranch'}[rate]]++;
  if(rate===-1 && jsRun(xs.map(x=>x===-1?0:x))!==js) mutants.missingAsZero++;
  if(rate===6) {
    const [a,b,c,d]=xs;
    const wrong14 = Math.floor((Math.max(0,6*d-(a+b+c))*14+300)/600);
    // Count dollar-result mismatches only; ignore rate-only mismatches here.
    if(wrong14!==cents) mutants.priorZeroIgnored++;
  }
  if(rate>0){
    const [a,b,c,d]=xs;
    const p=rate===14?a+b+c:0;
    const truncated=Math.floor(Math.max(0,6*d-p)*rate/600);
    const early=Math.floor((Math.max(0,d-Math.round(p/6))*rate+50)/100);
    if(early!==cents) mutants.earlyRound++;
    if(truncated!==cents) mutants.truncateCents++;
  }
}
for(const v of Object.values(mutants)) assert.ok(v>0);
console.log(JSON.stringify({distinctCases:cases.size,counts,threeWayDisagreements:0,brokenControlsCaught:mutants},null,2));
