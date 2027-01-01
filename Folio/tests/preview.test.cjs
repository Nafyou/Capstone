const test = require('node:test');
const assert = require('node:assert/strict');
const {preview,calculate} = require('../dist/tax.js');

test('preview never permits an incomplete worksheet', () => {
  const p = {2022:0,2025:240000};
  assert.equal(preview(p),14400);
  assert.equal(preview({...p,2025:0.25}),0.02);
  assert.equal(preview({...p,2023:'abc'}),null);
  assert.equal(preview({...p,2025:undefined}),null);
  assert.equal(preview({...p,2022:' '}),null);
  assert.equal(preview({2025:240000}),null);
  assert.equal(calculate(p).status,'missing');
  assert.equal(calculate(p).line24,null);
});

test('exhaustive 64 histories: early amount vs complete worksheet', () => {
  const levels = [0,120000,180000,240000];
  const counts = {withZero:[0,0,0,0],nonzero:[0,0,0,0]};
  for (const a of levels) for (const b of levels) for (const c of levels) {
    const records = {2022:a,2023:b,2024:c,2025:240000};
    const ref = calculate(records);
    const zero = [2022,2023,2024].find(y=>records[y]===0);
    const group = zero ? counts.withZero : counts.nonzero;
    const offer = zero ? {2025:240000,[zero]:0} : records;
    assert.equal(preview(offer),ref.line24);
    const partial = {2025:240000};
    let n=0;
    for(const y of [2022,2023,2024]) {
      partial[y]=records[y]; n++;
      if (preview(partial)!==null) break;
    }
    assert.equal(preview(partial),ref.line24);
    if (n<3) assert.equal(calculate(partial).status,'missing');
    group[0]++; group[1]+=3; group[2]+=n; group[3]+=zero?1:3;
  }
  assert.deepEqual(counts,{withZero:[37,111,67,37],nonzero:[27,81,81,81]});
});
