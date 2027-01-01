// Run separately after vendor.sh; no npm installation or browser required.
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
const {extract}=require('../dist/ocr.js');
const core=require('../dist/vendor/tesseract-core-lstm.wasm.js');
const read=file=>fs.readFileSync(path.join(__dirname,'..',file));
(async()=>{
  const mod=await core();
  mod.FS.writeFile('eng.traineddata',read('dist/vendor/eng.traineddata'));
  mod.FS.writeFile('/folio.cfg','tessedit_pageseg_mode 6\n');
  for(const [name,expected] of Object.entries({2022:120000,2023:180000,2024:240000,2025:240000,missing:null,conflict:null,sample:180000})){
    const api=new mod.TessBaseAPI();
    assert.equal(api.Init(null,'eng',1,'/folio.cfg'),0);
    mod.FS.writeFile('/input',read(name==='sample'?'dist/sample.jpg':'vision/examples/'+name+'.jpg'));
    assert.equal(api.SetImageFile(1,0),0);
    api.Recognize(null);
    const amount=extract({tsv:api.GetTSVText()},Number(name)||2023);
    console.log(name,amount);
    assert.equal(amount,expected);
    api.End();
  }
})().catch(e=>{console.error(e.message);process.exitCode=1;});
