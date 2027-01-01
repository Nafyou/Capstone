'use strict';
const $=id=>document.getElementById(id), sheet=$('sheet'), years=[2022,2023,2024,2025], bridge=window.FolioBridge;
const paths={
  check:'M4 13l5 5L20 6',close:'M6 6l12 12M6 18L18 6',zoom:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6M7 10h6M10 7v6',info:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 16v-5h-1m1-4h.01', 
  reset:'M4 10a8 8 0 1 1 1.7 7M4 4v6h6',sms:'M21 11c0 5-4 9-9 9a12 12 0 0 1-4-.8L3 21l1.3-5A9 9 0 1 1 21 11M8 11h.1m3.9 0h.1m3.9 0h.1',
  scan:'M3 8V5q0-2 2-2h3M16 3h3q2 0 2 2v3M21 16v3q0 2-2 2h-3M8 21H5q-2 0-2-2v-3M5 12h14',
  cam:'M3 6.8h4l2-3h6l2 3h3q2 0 2 2V18q0 2-2 2H4q-2 0-2-2V9q0-2 1-2.2M16 13a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  save:'M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4',
  count:'M4 6h16M4 12h8M4 18h6M17 10v8M13 14h8',wait:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 8v5m0 3h.01',undo:'M4 7h16M8 7V4h8v3M6 7l1 14h10l1-14'
};
const ico=k=>k?`<svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`:'';
const btn=(cmd,k,label,cl='icon',visible=false,attr='')=>`<button data-do="${cmd}" title="${label}" aria-label="${label}" class="${cl}" ${attr}>${ico(k)}${visible?label:''}</button>`;
const cta=(cmd,label,k='check',cls='cta')=>btn(cmd,k,label,cls,true);
const fmt=x=>x==null?'—':'$'+x.toLocaleString('en-US',{minimumFractionDigits:Number.isInteger(x)?0:2,maximumFractionDigits:2});
const inline=x=>x>=1000000?('$'+(x/1000000).toFixed(1)+'m'):x>=100000?('$'+(x/1000).toFixed(1).replace('.0','')+'k'):fmt(x);
const tab=(cmd,label,active)=>btn(cmd,'',label,'choice',true,'aria-pressed="'+active+'"');
let year,values,photos,review,changes,revision,toastTimer,pending,uploadYear,removed,locked=false,mode=bridge?'reviewer':'client';
const calc=()=>FolioTax.calculate(values);
function reset(){
 year=bridge?2022:2023;values=bridge?{}:{2022:120000,2023:null,2024:240000,2025:240000};
 photos={};changes=[];review=null;revision=1;removed=false;mode=bridge?'reviewer':'client';render();
}
function seal(){
 let d='';
 for(let i=0;i<=920;i++){
   const t=Math.PI*i/460,r=68+19*Math.cos(t*26);
   d+=(i?'L':'M')+(100+r*Math.cos(t)).toFixed(2)+' '+(100+r*Math.sin(t)).toFixed(2);
 }
 return `<svg class="stamp" viewBox="0 0 200 200" aria-hidden="true" fill="none" stroke="#4e7ec5" stroke-width=".65"><defs><path id="flower" d="${d}"/></defs>${Array.from({length:11},(_,j)=>`<use href="#flower" transform="rotate(${j*1.15} 100 100)"/>`).join('')}<circle cx="100" cy="100" r="95"/><circle cx="100" cy="100" r="93"/><circle cx="100" cy="100" r="41"/></svg>`;
}
const stamp=seal();
function paper(){
 let n=values[year]??(bridge?null:year===2023?180000:({2022:120000,2024:240000,2025:240000})[year]);
 return `<div class="holder ${photos[year]?'photo-holder':''}"><button class="paper" data-do="zoom" aria-label="See source ${year}">${photos[year]?`<img src="${photos[year]}" alt="${year} · Sample photo">`:`<span class="doc">${stamp}<span class="date">${year}</span><span class="fine">QRE · Sample ${n===0?'B':'A'}</span><span class="ruling"></span><span class="fine">Qualified research expenses</span><span class="evidence">${fmt(n)}</span><span class="end"><span class="fine">${year} / 12 · Folio</span><i></i></span></span>`}</button>${btn('zoom','zoom','See source','icon tool')}</div>`;
}
function folder(done){
 return `<svg class="folder" role="img" aria-label="Blue document folder, ${done?'all four documents received':'documents remaining'}" viewBox="0 0 560 430" fill="none">
 <defs>
 <linearGradient id="back" x1="130" y1="90" x2="390" y2="340" gradientUnits="userSpaceOnUse"><stop stop-color="#6686d9"/><stop offset="1" stop-color="#132557"/></linearGradient>
 <linearGradient id="face" x1="180" y1="150" x2="390" y2="370" gradientUnits="userSpaceOnUse"><stop stop-color="#527dd0"/><stop offset=".75" stop-color="#163d89"/><stop offset="1" stop-color="#10295c"/></linearGradient>
 <linearGradient id="paperface" x1="260" y1="45" x2="280" y2="307" gradientUnits="userSpaceOnUse"><stop stop-color="#fff"/><stop offset="1" stop-color="#eeeef1"/></linearGradient>
 <linearGradient id="metal" x1="420" y1="220" x2="434" y2="246" gradientUnits="userSpaceOnUse"><stop stop-color="#fff"/><stop offset=".4" stop-color="#a6b0c0"/><stop offset=".8" stop-color="#fafcff"/><stop offset="1" stop-color="#637081"/></linearGradient>
 <filter id="shadow"><feGaussianBlur stdDeviation="15"/></filter>
 <filter id="ss"><feDropShadow dx="0" dy="5" stdDeviation="8" flood-color="#0c2144" flood-opacity=".25"/></filter>
 <pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 .8h4M1 3h2" stroke="#c7dcff" stroke-width=".45" opacity=".17"/><path d="M0 1.4h3M2 3.8h2" stroke="#071c4a" stroke-width=".3" opacity=".24"/></pattern>
 </defs>
 <ellipse cx="285" cy="373" rx="185" ry="24" fill="#182949" opacity=".18" filter="url(#shadow)"/>
 <g transform="rotate(-6 280 200)">
 <path d="M105 112Q105 100 119 100H190Q202 100 210 109L225 127H451Q467 127 467 143V345Q467 362 452 362H120Q105 362 105 345Z" fill="url(#back)" stroke="#1b346e" stroke-width="1.5"/>
 <g transform="rotate(7 270 210)" filter="url(#ss)"><rect x="174" y="75" width="236" height="263" rx="4" fill="#e5e8ee"/><path d="M193 107H290M193 125H350" stroke="#b4bfcd" stroke-width="5"/></g>
 <g transform="rotate(-5 270 210)" filter="url(#ss)"><rect x="147" y="73" width="236" height="263" rx="4" fill="#f5f7fa"/><path d="M167 102H269" stroke="#acb6c7" stroke-width="5"/></g>
 <g filter="url(#ss)">
 <rect x="162" y="56" width="240" height="273" rx="5" fill="url(#paperface)"/>
 <path d="M187 83H377M187 135H377M187 157H377M187 183H377M187 209H377M187 235H377" stroke="#d5dce5" stroke-width="1"/>
 <text x="187" y="114" font-family="system-ui" font-size="19" font-weight="650" fill="#172b4d">2023</text>
 <text x="377" y="113" font-family="system-ui" font-size="11" text-anchor="end" fill="#6e7889">Form 6765</text>
 <path d="M187 147H291M187 173H316M187 200H280" stroke="#c1cad7" stroke-width="5" stroke-linecap="round"/>
 </g>
 <path d="M94 178Q94 164 109 164H447Q463 164 463 180L473 337Q474 354 457 357H126Q108 357 106 340Z" fill="url(#face)" stroke="#1d3e80" stroke-width="1.5"/>
 <path d="M94 178Q94 164 109 164H447Q463 164 463 180L473 337Q474 354 457 357H126Q108 357 106 340Z" fill="url(#grain)"/>
 <path d="M106 178H449M118 337Q119 345 129 345H456" stroke="#a5b9ee" stroke-opacity=".46"/>
 <path d="M103 186L115 331Q116 346 131 346H451" stroke="#c4d5ff" stroke-opacity=".38" stroke-dasharray="1.2 2.9"/>
 <text x="140" y="315" font-family="system-ui" letter-spacing="5" font-size="15" font-weight="600" fill="#a8bbe5">FOLIO</text>
 <path d="M464 212H422Q405 212 405 229V244Q405 257 421 257H468Z" fill="#1a366d" stroke="#798fbd" stroke-opacity=".8"/>
 <circle cx="425" cy="234" r="10" fill="url(#metal)" stroke="#9eacc3"/><circle cx="425" cy="234" r="5.5" fill="#bac3d2"/>
 </g>
 <g transform="translate(423,89)"><circle r="37" fill="white" stroke="#dce2ed" stroke-width="1.5" filter="url(#ss)"/>
 ${done?'<circle r="25" fill="#e3f1e9"/><path d="M-12 0l8 8 17-18" stroke="#287d60" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>':'<circle r="25" fill="#e7edf9"/><path d="M-10 0H10M0-10V10" stroke="#194ec4" stroke-width="3.5" stroke-linecap="round"/>'}
 </g></svg>`;
}
function renderClient(){
 const done=Boolean(review&&calc().status==='ready'),miss=calc().missing.filter(y=>!photos[y]),complete=miss.length===0,single=miss.length===1&&miss[0]===2023;
 $('tools').innerHTML=btn('sms','sms','Text START · Demo')+btn('reset','reset','Reset')+btn('info','info','How it works');
 $('result').innerHTML=`<span class="eyebrow">${done?'Finished · 2025':complete?'Received · 2025':'Tax preparation · 2025'}</span><h1>${done?'Your workpaper is ready.':complete?'You’ve done your part.':single?'One more document.':'A little more to go.'}</h1><p class="intro">${done?'Save your reviewed practice workpaper.':complete?'Your sample records are ready for the specialist to check.':single?'Let’s finish your research expense records.':'A few sample records are still needed.'}</p>`;
 $('stage').innerHTML='<button class="folder-button" data-do="'+(complete?'specialist':single?'photo':'specialist')+'" aria-label="'+(complete?'See specialist view':single?'Add 2023 photo':'Continue with specialist')+'">'+folder(complete)+'</button>'+'<div class="caption"><span>'+ (complete?'Documents received':'Your records')+'</span><strong>'+ (4-miss.length) +' of 4</strong></div>';
 $('years').innerHTML=years.map(y=>{
 const found=photos[y]!=null||values[y]!=null;
 return `<div class="client-year"><span class="status-circle ${found?'received':'needed'}">${found?ico('check'):'<span></span>'}</span><strong>${y}</strong><span class="state">${found?'Received':'Needed'}</span></div>`;
 }).join('');
 $('actions').innerHTML=done?paired(cta('save','Save workpaper','save'))+'<div class="links">'+btn('specialist','','See specialist view','',true)+'</div>':complete?paired(cta('specialist','See specialist view',''))+'<div class="links">'+btn('replace','','Replace 2023 photo','',true)+'</div>':single?paired(cta('photo','Add 2023 photo','cam'))+'<div class="client-options">'+btn('scan','','Try a sample','textbutton',true)+btn('help','','Not sure what to send?','helpbutton',true)+'</div><div class="advanced">'+btn('specialist','','Specialist view','',true)+'</div>':paired(cta('specialist','Continue with specialist',''));
}
function render(){
 $('layout').className=mode;
 $('step').textContent=mode==='client'?'Your documents':'Specialist review';
 if(mode==='client'&&!bridge)return renderClient();
 const c=calc(),ready=c.status==='ready',preview=!ready?FolioTax.preview?.(values):null,num=fmt(c.line24??preview),missing=values[year]==null;
 $('tools').innerHTML=(bridge?'':btn('sms','sms','Text START · Demo'))+(!bridge?btn('client','','Your documents','navtext',true):'')+btn('reset','reset','Reset')+btn('info','info','How it works');
 $('result').innerHTML=`<div class="label">Estimated credit · Line 24 ${btn('math','count','See calculation')}</div><div class="money ${num.length>12?'xl':num.length>8?'lg':''}"><b>${num}</b>${ready?`<small>${c.rate===0.06?6:14}% rate</small>`:''}</div><div class="tag ${review?'ok':!ready?'warn':''}">${ico(review?'check':!ready?'wait':'info')}${review?'Practice workpaper ready.':preview!=null?'Preview · 6%':!ready?c.missing[0]+' missing':removed?'Review again':'Ready for review'}</div>`;

 $('years').innerHTML=years.map(y=>{
  const n=values[y],miss=n==null;
  return `<button class="year ${preview!=null&&miss?'ghost':''}" id="y${y}" data-do="${y}" aria-pressed="${year===y}" aria-label="${y}: ${miss?'Missing':fmt(n)}"><span>${y}</span><strong class="${fmt(n).length>10?'long-number':''}" title="${fmt(n)}">${fmt(n)}</strong><span class="${miss?'warn':'ok'}">${ico(miss?'wait':'check')}</span></button>`;
 }).join('');
 $('stage').innerHTML='<div class="source-head"><span class="eyebrow">Research expenses · '+year+'</span><h1>'+ (review?'Review complete':missing?'Check the '+year+' amount.':'Check the sources.')+'</h1></div>'+paper()+`<div class="tray">${!bridge&&year===2023&&!photos[year]?tab('sample','$180,000',values[year]!==0&&!photos[year])+tab('zero','$0',values[year]===0&&!photos[year])+btn('scan','scan','Scan sample','choice',true):!bridge&&year===2023&&photos[year]?tab('swap','Switch sample to $0',false):''}${!bridge&&!missing?btn('remove','undo','Clear '+year):''}</div>`;
 let act=review?(bridge?cta('return',locked?'Returned':'Return workpaper','check','cta done'):cta('save','Save workpaper','save','cta done')):missing&&photos[year]?cta('enter','Check '+year,'scan'):missing?cta('confirm','Confirm '+fmt(defaults[year])):!ready?cta(String(c.missing[0]),'Check '+c.missing[0],'scan'):cta('review','Mark reviewed');
 $('actions').innerHTML=`<div class="pair">${act}${bridge?(photos[year]?btn('enter','scan','Enter the amount shown'):''):btn('photo','cam','Add sample photo')}</div><div class="links">${btn('math','','See calculation','',true)} ${!bridge&&!Object.values(photos).some(Boolean)?btn('quick','','Quick estimate','',true):''}${!bridge&&photos[year]?btn('enter','','Edit amount','',true):''}</div>`;
 if(preview!=null)$('actions').insertAdjacentHTML('beforeend','<div class="inside" style="text-align:center">Still needed for review · '+c.missing.join(' / ')+'</div>');
 if(locked)document.querySelectorAll('[data-do]').forEach(b=>{if(!['info','zoom','math'].includes(b.dataset.do)&&!years.includes(+b.dataset.do))b.disabled=true});

}
const defaults={2022:120000,2023:180000,2024:240000,2025:240000};
function edit(n,photo=null){
 if(locked)return;
 changes.push([++revision,year,values[year],n,photo?'Photo':n==null?'Cleared':'Sample '+(n===0?'B':'A')]);
 if(review)removed=true;
 review=null;values[year]=n;photos[year]=photo;
 if(sheet.open)sheet.close();pending=null;
 if(bridge&&n!=null&&calc().missing.length)year=calc().missing[0];
 render();
}
function show(title,html){
 sheet.innerHTML=`<div class="row"><h2 id="heading">${title}</h2>${btn('close','close','Close')}</div>${html}`;
 if(!sheet.open)sheet.showModal();sheet.scrollTop=0;
}
function toast(msg){clearTimeout(toastTimer);$('toast').hidden=false;$('toast').textContent=msg;toastTimer=setTimeout(()=>$('toast').hidden=true,3200)}
function breakdown(){
 const c=calc();
 return '<div>'+[20,21,22,23,24].map((l,i)=>`<div class="reviewline"><span>${l} · ${['2025','2022–24','21 ÷ 6','20 − 22',c.rate===.06?'20 × 6%':c.rate===.14?'23 × 14%':'?'][i]}</span>${fmt(c['line'+l])}</div>`).join('')+'</div>';
}
function sources(){
 return years.map(y=>`<div class="reviewline"><span>${y} · ${photos[y]?'Photo':values[y]===0?'B':'A'}</span>${fmt(values[y])}</div>`).join('');
}
function save(){
 if(!review||review.revision!==revision||calc().status!=='ready'||bridge||!agree())return;
 const out=`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:"><title>Folio · Practice workpaper</title><style>body{max-width:700px;margin:35px auto;padding:0 16px;font:16px/1.5 system-ui;color:#112952}.reviewline{display:flex;justify-content:space-between;border-bottom:1px solid #ccd6e0;padding:7px 0}small{overflow-wrap:anywhere}img{max-width:100%}section{break-inside:avoid}</style><h1>Folio · Practice workpaper</h1><strong>Not for filing · 2025 Form 6765 / B</strong><p>Independent arithmetic check passed · Demo review · ${review.at} · v${review.revision}</p><h2>Qualified research expenses</h2>${sources()}<h2>Line 24</h2>${breakdown()}<p>Negative differences floor at zero. Amounts rounded to cents for display only. Lines 22–23 skipped at 6%.</p><h2>Changes</h2>${changes.map(([v,y,a,b,src])=>`<p>v${v} · ${y} · ${src} · ${fmt(a)} → ${fmt(b)}</p>`).join('')}${$('scope').innerHTML.split('<p><strong>Practice only.')[0]}<p>www.irs.gov/instructions/i6765</p>${years.map(y=>`<section><h3>${y} · ${fmt(values[y])}</h3>${photos[y]?`<img alt="${y}" src="${photos[y]}">`:'Synthetic ledger · Sample '+(values[y]===0?'B':'A')}</section>`).join('')}</html>`;
 const url=URL.createObjectURL(new Blob([out],{type:'text/html'})),a=document.createElement('a');a.href=url;a.download='Folio-6765-2025-v'+revision+'.html';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);
}


const paired=(...items)=>'<div class="pair">'+items.join('')+'</div>';
const agree=()=>globalThis.FolioCheck?.agrees(values,calc())===true;
const promptText='Any year with no qualified research expenses? Show that year first. Otherwise, upload all three.';
function choose(y){
 if(mode==='client'){pending=null;uploadYear=2023;return show('Add your photo','<p>Use a sample document only. No real tax records.</p>'+paired(cta('upload','Choose photo','cam'))+paired(cta('scan','Try a sample','scan','choice')))}
 pending=null;uploadYear=y;
 show('Sample photos','<p>Sample photos only. No real tax records. Photos stay on this device.</p><div class="photo-tabs">'+years.map(yy=>tab('pick'+yy,yy,yy===y)).join('')+'</div>'+paired(cta('upload','Add '+y+' photo','cam'))+(y===2023?paired(cta('scan','Scan sample','scan','choice')):''));
}
async function loadPhoto(src,y,existing=false){
 const ticket=pending={year:y};
 show('Check '+y,'<p>Opening photo…</p>');
 const im=new Image();
 try{
  im.src=src; await im.decode();
  if(pending!==ticket||!sheet.open)return;
  const cv=document.createElement('canvas'),ratio=Math.min(1,2000/Math.max(im.width,im.height));
  cv.width=Math.max(1,Math.round(im.width*ratio));cv.height=Math.max(1,Math.round(im.height*ratio));
  cv.getContext('2d').drawImage(im,0,0,cv.width,cv.height);
  ticket.url=existing?src:cv.toDataURL('image/jpeg',.94);
  if(mode==='client'&&!existing&&!bridge){
   year=y;edit(null,ticket.url);return;
  }
  const old=existing?values[y]:null;
  show('Check '+y,'<img class="zoom" alt="Check against photo" src="'+ticket.url+'"><label for="entry">Qualified research expenses · '+y+'</label><div class="edit">$<input autocomplete="off" type="text" inputmode="decimal" id="entry" placeholder="Enter the amount shown" maxlength="18" value="'+(old??'')+'"></div><div id="status" class="inside" aria-live="polite">Check against photo</div>'+paired(cta('accept','Use this amount')));
  const input=$('entry');
  input.oninput=()=>{ticket.changed=true;$('status').textContent='Check against photo'};
  input.onkeydown=e=>{if(e.key==='Enter')accept()};
  if(old!=null)return;
  $('status').textContent='Reading…';
  let n=null;
  try{n=await Promise.race([globalThis.FolioOCR?.suggest(cv,y),new Promise(resolve=>setTimeout(()=>resolve(null),52000))])}catch{}
  if(pending!==ticket||!sheet.open||ticket.changed||$('entry')!==input)return;
  if(Number.isFinite(n)){input.value=n;$('status').textContent='Check against photo'}
  else $('status').textContent='Couldn’t read this. Enter the amount shown.';
 }catch{if(ticket===pending&&sheet.open)show('Try another photo',src==='sample.jpg'?'<p>Open the sample from Photos or use the sample ledger.</p>'+paired(cta('photo','Add sample photo','cam')):'<p>Use a clear JPEG, PNG or WebP.</p>')}
 finally{if(src.startsWith('blob:'))URL.revokeObjectURL(src)}
}
function accept(){
 if(!pending?.url||!sheet.open||!$('entry'))return;
 const n=FolioTax.calculate({2025:$('entry').value}).line20;
 if(n==null){$('status').textContent='Enter $0 to $999,999,999.99.';return}
 year=pending.year;edit(n,pending.url);
}
$('upload').onchange=e=>{
 const f=e.target.files[0];e.target.value='';
 if(!f||bridge||!sheet.open)return;
 if(f.size>12582912||!/^image\/(jpeg|png|webp)$/.test(f.type))return show('Try another photo','<p>JPEG, PNG or WebP · 12 MB max.</p>'+paired(cta('photo','Try again','cam')));
 loadPhoto(URL.createObjectURL(f),uploadYear);
};
async function command(cmd){
 if(cmd==='client'&&!bridge){mode='client';render();return}
 if(cmd==='specialist'&&!bridge){
  mode='reviewer';year=calc().missing[0]||2023;render();
  if(photos[year]&&values[year]==null)return loadPhoto(photos[year],year,true);
  return;
 }
 if(cmd==='help'&&!bridge)return show('Not sure what to send?','<img class="zoom" src="sample.jpg" alt="Synthetic 2023 Form 6765 extract showing line 28 and $180,000"><p>Look for the 2023 total on line 28 of this sample. Your specialist checks the amount.</p>'+paired(cta('scan','Try this sample','scan')));
 if(cmd==='close'){pending=null;sheet.close();return}
 if(cmd==='info')return show('2025 · 6765 / 24',$('scope').innerHTML);
 if(cmd==='math')return show('2025 · 6765 / 24',breakdown()+$('scope').innerHTML);
 if(cmd==='zoom'&&sheet.open)return sheet.close();
 if(cmd==='zoom')return show('Source · '+year,photos[year]?'<img class="zoom" src="'+photos[year]+'" alt="Photo">':paper());
 if(years.includes(+cmd)){year=+cmd;pending=null;render();return}
 if(locked)return;
 if(cmd==='enter'&&photos[year])return loadPhoto(photos[year],year,true);
 if(cmd==='accept')return accept();
 if(cmd==='review'&&calc().status==='ready'){
  if(!agree())return show('Review paused','<p>Independent arithmetic check unavailable or inconsistent.</p>');
  return show('Review · 2025',sources()+breakdown()+'<p class="inside">Practice workpaper · Not for filing</p><label><input id="attest" type="checkbox"> I checked the four amounts against their sources.</label>'+paired(cta('approve','Mark reviewed')));
 }
 if(cmd==='approve'&&calc().status==='ready'&&agree()){
  if(!$('attest')?.checked){$('attest')?.focus();return}
  review={at:new Date().toISOString(),revision};sheet.close();render();return;
 }
 if(cmd==='reset')return show('Clear the case?','<p>'+(bridge?'This removes your entries only.':'This removes your entries and photos from the demo.')+'</p>'+paired(cta('clear','Clear','undo'),cta('close','Keep','','choice')));
 if(cmd==='clear'){pending=null;sheet.close();if(bridge){year=2022;review=null;values={};revision++;render()}else reset();return}
 if(bridge){
  if(cmd==='return'&&review?.revision===revision&&calc().status==='ready'&&agree()){
   locked=true;document.querySelectorAll('[data-do]').forEach(b=>b.disabled=true);
   try{
    if(!(await bridge.submit({...values}))?.ok)throw Error();
    toast('Workpaper returned');
   }catch{locked=false;toast('Return not confirmed. Check the case.')}
   render();
  }
  return;
 }
 if(cmd.startsWith('pick')&&years.includes(+cmd.slice(4)))return choose(+cmd.slice(4));
 switch(cmd){
  case 'save':return save();
  case 'confirm':return photos[year]?loadPhoto(photos[year],year,true):edit(defaults[year]);
  case 'sample':return edit(180000);
  case 'zero':return edit(0);
  case 'swap':return show('Switch sample?','<p>This replaces the 2023 photo with the simulated zero-expense record and clears any previous review.</p>'+paired(cta('zero','Switch sample to $0')));
  case 'remove':return edit(null);
  case 'photo':case 'replace':return choose(mode==='client'?2023:year);
  case 'upload':return $('upload').click();
  case 'scan':return loadPhoto('sample.jpg',2023);
  case 'quick':return show('Quick estimate','<p>2022–24 · '+promptText+'</p><div class="reviewline"><span>2025</span>$240,000</div><div class="reviewline"><span>2023 · Sample B</span>$0</div>'+paired(cta('preview','Reset to try $0')));
  case 'preview':reset();mode='reviewer';values[2022]=values[2024]=null;return edit(0);
  case 'sms':return show('Text START · Demo','<p>Text START, not documents.</p>'+cta('start','START','','sms'));
  case 'start':return show('Text START · Demo','<div class="sms" style="width:max-content">START</div><div class="reply">2022–24 · '+promptText+btn('photo','','Open portal','',true)+'</div><p class="inside">Simulated · Never text tax records.</p>');
 }
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-do]');if(b&&!b.disabled)command(b.dataset.do)});
sheet.addEventListener('cancel',()=>{pending=null});
async function init(){
 if(!bridge&&!location.pathname.endsWith('/desk/'))return reset();
 try{
  const list=await bridge.list();
  if(list.length!==4||years.some(y=>!/^data:image\/(?:png|jpeg);base64,[a-zA-Z0-9+/]+=*$/.test(list.find(x=>x.year===y)?.dataUrl)))throw Error();
  reset();photos=Object.fromEntries(list.map(x=>[x.year,x.dataUrl]));render();
 }catch{$('result').textContent='Case unavailable. Check the four photos.'}
}
init();

