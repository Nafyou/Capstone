// Minimal DOM to exercise the same command router as the browser; not a rendering test.
const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm'),fs=require('node:fs');
const run=async bridge=>{
 const nodes={};let download;
 const get=id=>nodes[id]??={addEventListener(){},innerHTML:'',insertAdjacentHTML(_,s){this.innerHTML+=s},close(){this.open=false},showModal(){this.open=true},focus(){}};
 const env={atob,Blob,Image:class{width=900;height=650;async decode(){}},FolioOCR:{suggest:async()=>180000},location:{pathname:bridge?'/desk/':'/'},FolioBridge:bridge,addEventListener(){},requestAnimationFrame(){},setTimeout(){},clearTimeout(){},innerWidth:390,
 URL:{createObjectURL(blob){download=blob;return 'blob:'}}, document:{addEventListener(){},getElementById:get,querySelectorAll:()=>[],body:{append(){}},createElement:(tag)=>tag==='canvas'?{getContext:()=>({drawImage(){}}),toDataURL:()=> 'data:image/jpeg;base64,YQ=='}:({click(){},remove(){}})}};
 env.window=env;vm.createContext(env);
 for(const name of ['tax','check','folio'])vm.runInContext(fs.readFileSync(__dirname+'/../dist/'+name+'.js','utf8'),env);
 await new Promise(r=>setImmediate(r));
 return {do:env.command,read:code=>vm.runInContext(code,env),get,file:()=>download};
};
test('Review requires source, human attestation and independent check; edits invalidate',async()=>{
 const a=await run();assert.match(a.get('result').innerHTML,/One more document/);await a.do('specialist');assert.match(a.get('result').innerHTML,/2023 missing/);
 await a.do('review');assert(!a.get('sheet').open);
 await a.do('confirm');assert.match(a.get('result').innerHTML,/\$21,000/);
 const check=a.read('FolioCheck');a.read('FolioCheck=null');await a.do('review');
 assert.match(a.get('sheet').innerHTML,/Review paused/);a.read('globalThis.FolioCheck=undefined');
 a.read('globalThis').FolioCheck=check;
 await a.do('review');await a.do('approve');assert.equal(a.read('review'),null);
 a.get('attest').checked=true;await a.do('approve');await a.do('save');
 assert.match(await a.file().text(),/\$21,000/);await a.do('zero');
 assert.match(a.get('result').innerHTML,/\$14,400/);assert.equal(a.read('review'),null);
});
test('A preview does not unlock signoff',async()=>{
 const a=await run();await a.do('quick');await a.do('preview');assert.match(a.get('result').innerHTML,/Preview · 6%/);
 assert.match(a.get('result').innerHTML,/\$14,400/);assert.equal(a.read('calc().missing.length'),2);
 await a.do('review');await a.do('save');assert(!a.get('sheet').open);assert(!a.file());
});
test('Relay requires all four, disables samples and locks on successful return',async()=>{
 let result;const a=await run({list:async()=>[2022,2023,2024,2025].map(year=>({year,dataUrl:'data:image/jpeg;base64,YQ=='})),submit:async input=>{result=input;return {ok:true}}});
 await a.do('sample');await a.do('zero');assert.equal(a.read('calc().missing.length'),4);
 for(const n of [120000,180000,240000,240000])a.read('edit('+n+',photos[year])');
 await a.do('review');a.get('attest').checked=true;await a.do('approve');await a.do('return');
 assert.equal(result[2023],180000);assert.equal(a.read('locked'),true);
});

test('Client photo intake remains unreviewed until specialist checks the image',async()=>{
 const a=await run();await a.do('help');assert.match(a.get('sheet').innerHTML,/line 28/);await a.do('close');
 await a.do('scan');assert.match(a.get('result').innerHTML,/You’ve done your part/);assert.equal(a.read('values[2023]'),null);assert.match(a.read('photos[2023]'),/^data:image/);
 await a.do('specialist');assert.match(a.get('sheet').innerHTML,/Qualified research expenses/);assert.equal(a.get('entry').value,180000);await a.do('accept');
 assert.match(a.get('result').innerHTML,/\$21,000/);await a.do('review');a.get('attest').checked=true;await a.do('approve');
 await a.do('client');assert.match(a.get('result').innerHTML,/Your workpaper is ready/);await a.do('save');assert.match(await a.file().text(),/data:image/);
 await a.do('specialist');await a.do('swap');assert.match(a.get('sheet').innerHTML,/clears any previous review/);await a.do('zero');assert.equal(a.read('review'),null);assert.equal(a.read('photos[2023]'),null);assert.match(a.get('result').innerHTML,/\$14,400/);await a.do('remove');await a.do('client');assert.match(a.get('result').innerHTML,/One more document/);
});
