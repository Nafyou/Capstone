// Synthetic extracts only. Never post, persist or confirm a number.
(function(root){
  'use strict';
  const base = typeof document==='undefined' ? null : new URL('vendor/', document.currentScript.src).href;
  function extract(data, year) {
    if (!/^(2022|2023|2024|2025)$/.test(String(year)) || typeof data?.tsv !== 'string') return null;
    const rows = new Map();
    for (const record of data.tsv.split(/\r?\n/)) {
      const c = record.split('\t');
      if (c[0] !== '5') continue;
      if (c.length !== 12) return null;
      const key = c.slice(1,5).join(':');
      if (!rows.has(key)) rows.set(key,[]);
      rows.get(key).push({text:c[11],score:Number(c[10])});
    }
    const lines = [...rows.values()].map(words=>({
      text:words.map(w=>w.text).join(' '),
      clear:words.every(w=>w.score>=75 && w.score<=100),
      last:words[words.length-1].score
    }));
    const form = lines.filter(l=>/\bForm\b/i.test(l.text));
    const header = lines.filter(l=>/\bTax year\b/i.test(l.text));
    if (form.length!==1 || !form[0].clear || !/^Form 6765 SYNTHETIC EXTRACT$/i.test(form[0].text)) return null;
    if (header.length!==1 || !header[0].clear || header[0].last<90 ||
        !/^Section B Rev\.? 20\d\d Tax year 20\d\d$/i.test(header[0].text) ||
        !header[0].text.endsWith(String(year))) return null;
    const target = Number(year)<2024 ? '28' : '20';
    const matches = lines.filter(l=>l.text.startsWith(target+' ') || /qualified research expenses/i.test(l.text));
    if (matches.length!==1 || !matches[0].clear || matches[0].last<90) return null;
    const m = /^(28|20) Total qualified research expenses \$(\d{1,3}(?:,\d{3}){0,2}\.\d{2})$/i.exec(matches[0].text);
    if (!m || m[1]!==target) return null;
    return Number(m[2].replace(/,/g,''));
  }
  let script;
  function load(){
    if (!script) script = new Promise((resolve,reject)=>{
      const el=document.createElement('script');
      el.src=base+'tesseract.min.js';
      el.onload=()=>resolve(root.Tesseract);
      el.onerror=()=>{script=null; reject(new Error('OCR unavailable'));};
      document.head.append(el);
    });
    return script;
  }
  async function suggest(image,year) {
    let worker,timer,expired=false;
    async function run(){
      const ocr=await load();
      if (expired) return null;
      worker=await ocr.createWorker('eng',1,{
        workerPath:base+'worker.min.js',workerBlobURL:false,
        corePath:base+'tesseract-core-lstm.wasm.js',langPath:base.slice(0,-1),
        cacheMethod:'none',gzip:false,errorHandler:()=>{}
      });
      if (expired) {await worker.terminate(); return null;}
      await worker.setParameters({tessedit_pageseg_mode:'6'});
      if (expired) return null;
      const result=await worker.recognize(image,{},{text:false,tsv:true});
      return extract(result.data,year);
    }
    try {
      return await Promise.race([run(),new Promise(resolve=>{timer=setTimeout(()=>resolve(null),50000);})]);
    } catch { return null; }
    finally {
      expired=true;
      clearTimeout(timer);
      if(worker) worker.terminate().catch(()=>{});
    }
  }
  if (typeof module==='object' && module.exports) module.exports={extract,suggest};
  else root.FolioOCR=Object.freeze({suggest});
})(globalThis);
