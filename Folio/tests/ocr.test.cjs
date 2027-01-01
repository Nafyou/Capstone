const {extract,suggest}=require('../dist/ocr.js');
const test=require('node:test');
const assert=require('node:assert/strict');
const target='28 Total qualified research expenses $180,000.00';
function page(row=target,confidence=96){
  const lines=['Form 6765 SYNTHETIC EXTRACT','Section B Rev. 2023 Tax year 2023', '27 Previous line $0.00', ...row.split('\n'), '29 Prior three years $540,000.00'];
  return {tsv:lines.flatMap((line,i)=>line.split(' ').map((word,j)=>
    [5,1,1,1,i+1,j+1,0,0,100,20,word.startsWith('$')?confidence:96,word].join('\t'))).join('\n')};
}
test('only suggest the requested row and year',()=>{
  assert.equal(extract(page(),2023),180000);
  assert.equal(extract(page(target.replace('180,000','0')),2023),0);
  assert.equal(extract(page(),2022),null);
  assert.equal(extract(page(target.replace('28','20')),2023),null);
  assert.equal(extract(page(target,89),2023),null);
  assert.equal(extract(page(target,NaN),2023),null);
  assert.equal(extract(page(target+'\n'+target),2023),null);
  assert.equal(extract(page(target.replace('180,000','1,8000')),2023),null);
  assert.equal(extract(page('28 Total qualified research expenses'),2023),null);
  assert.equal(extract({},2023),null);
});
test('no browser returns manual fallback',async()=>assert.equal(await suggest(null,2023),null));
