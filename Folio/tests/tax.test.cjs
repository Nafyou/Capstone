'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {calculate} = require('../dist/tax.js');
const fixture = Object.freeze({2022:120000,2023:180000,2024:240000,2025:240000});
const run = edits => calculate({...fixture,...edits});
test('browser entry and Node agree, without dependencies',()=>{
  const context = {};
  require('node:vm').runInNewContext(require('node:fs').readFileSync(require.resolve('../dist/tax.js'),'utf8'),context);
  assert.deepEqual(JSON.parse(JSON.stringify(context.FolioTax.calculate(fixture))),calculate(fixture));
});
test('2025 line trace for the full history',()=>{
  assert.deepEqual(calculate(fixture),{status:'ready',missing:[],invalid:[],rate:0.14,
    line20:240000,line21:540000,line22:90000,line23:150000,line24:21000});
});
test('zero in any prior year skips line 22 and 23, no division by history',()=>{
  for(const y of [2022,2023,2024]) for(const x of [0,'0','0.00','$0.00']) {
    const r = run({[y]:x});
    assert.equal(r.line21,540000-fixture[y]);
    assert.deepEqual([r.rate,r.line22,r.line23,r.line24],[0.06,null,null,14400]);
  }
  assert.equal(run({2022:0,2023:0,2024:0}).line24,14400);
});
test('a missing year is never a numeric zero, even alongside a known zero',()=>{
  for(const y of [2022,2023,2024,2025]) for(const x of [null,undefined,'','  ','\n']) {
    const r=run({2022:0,[y]:x});
    assert.deepEqual([r.status,r.missing,r.rate,r.line24],['missing',[y],null,null]);
  }
  assert.deepEqual(calculate({}).missing,[2022,2023,2024,2025]);
  assert.equal(calculate(Object.create(fixture)).line24,null);
});
test('failed parses stop the estimate and identify the specific problem year',()=>{
  for(const x of ['1.234','100 000','1,20','infinity','1e6', '12.', '$','-1','<img>','123-',
    -1,false,true,{},[],NaN,Infinity,0.123,1000000000]) {
    const r=run({2023:x,2024:null});
    assert.deepEqual([r.status,r.invalid,r.missing,r.line24],['invalid',[2023],[2024],null]);
  }
});
test('dollar strings and supported limits',()=>{
  assert.deepEqual(run({2023:' $180,000.00 '}),calculate(fixture));
  assert.equal(run({2022:'999999999.99',2023:'$999,999,999.99',2024:999999999.99,2025:999999999.99}).line24,70000000);
});
test('floor on line 23; current zero is not a prior zero',()=>{
  for(const x of [0,89999,90000]) {
    const r=run({2025:x});
    assert.deepEqual([r.rate,r.line23,r.line24],[0.14,0,0]);
  }
});
test('cents: half up at final step, never feed rounded displays back into line 24',()=>{
  assert.equal(run({2022:0,2025:'0.25'}).line24,0.02);
  assert.equal(run({2025:'90000.25'}).line24,0.04);
  // 0.14 × (4 – 3/6) cents = 0.49 cent, not 0.14 × 4 cents.
  assert.equal(run({2022:0.01,2023:0.01,2024:0.01,2025:0.04}).line24,0);
});
test('10,000 small grids match a separate integer-cents reference',()=>{
  const vals = [0,1,2,3,4,9,25,100,9999,1000001];
  for(const a of vals) for(const b of vals) for(const c of vals) for(const d of vals) {
    const expected = a*b*c===0 ? Math.round(d*3/50) : Math.round(Math.max(0,42*d-7*(a+b+c))/300);
    assert.equal(calculate({2022:a/100,2023:b/100,2024:c/100,2025:d/100}).line24,expected/100);
  }
});
