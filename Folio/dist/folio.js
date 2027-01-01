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
let year,values,photos,review,changes,revision,toastTimer,pending,uploadYear,removed,locked=false;
const calc=()=>FolioTax.calculate(values);
function reset(){
 year=bridge?2022:2023;values=bridge?{}:{2022:120000,2023:null,2024:240000,2025:240000};
 photos={};changes=[];review=null;revision=1;removed=false;render();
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
 return `<div class="holder"><button class="paper" data-do="zoom" aria-label="See source ${year}">${photos[year]?`<img src="${photos[year]}" alt="${year} · Sample photo">`:`<span class="doc">${stamp}<span class="date">${year}</span><span class="fine">QRE · Sample ${n===0?'B':'A'}</span><span class="ruling"></span><span class="fine">Qualified research expenses</span><span class="evidence">${fmt(n)}</span><span class="end"><span class="fine">${year} / 12 · Folio</span><i></i></span></span>`}</button>${btn('zoom','zoom','See source','icon tool')}</div>`;
}
function render(){
 const c=calc(),ready=c.status==='ready',preview=!ready?FolioTax.preview?.(values):null,num=fmt(c.line24??preview),missing=values[year]==null;
 $('tools').innerHTML=(bridge?'':btn('sms','sms','Text START · Demo'))+btn('reset','reset','Reset')+btn('info','info','How it works');
 $('result').innerHTML=`<div class="label">2025 · 6765 / 24 ${btn('math','count','See calculation')}</div><div class="money ${num.length>12?'xl':num.length>8?'lg':''}"><b>${num}</b>${ready?`<small>${c.rate===0.06?6:14}% rate</small>`:''}</div><div class="tag ${review?'ok':!ready?'warn':''}">${ico(review?'check':!ready?'wait':'info')}${review?'Reviewed · Demo':preview!=null?'Preview · 6%':!ready?c.missing[0]+' missing':removed?'Review again':'For review'}</div>`;
 const max=Math.max(...Object.values(values).filter(Number.isFinite),1);
 $('years').innerHTML=years.map(y=>{
  const n=values[y],miss=n==null;
  return `<button class="year ${preview!=null&&miss?'ghost':''}" id="y${y}" data-do="${y}" aria-pressed="${year===y}" aria-label="${y}: ${miss?'Missing':fmt(n)}"><span>${y}</span><span class="track ${miss?'pending':''}"><i style="width:${(n||0)*100/max}%"></i></span><strong title="${fmt(n)}">${window.innerWidth<=820 && fmt(n).length>8?inline(n):fmt(n)}</strong><span class="${miss?'warn':'ok'}">${ico(miss?'wait':'check')}</span></button>`;
 }).join('');
 $('stage').innerHTML=paper()+`<div class="tray">${!bridge&&year===2023?tab('sample','$180,000',values[year]!==0&&!photos[year])+tab('zero','$0',values[year]===0&&!photos[year])+btn('scan','scan','Scan sample','choice',true):btn('zoom','zoom','See source','choice',true)}${!bridge&&!missing?btn('remove','undo','Clear '+year):''}</div>`;
 let act=review?(bridge?cta('return',locked?'Returned':'Return workpaper','check','cta done'):cta('save','Save workpaper','save','cta done')):bridge&&missing?cta('enter','Check '+year,'scan'):missing?cta('confirm','Confirm '+fmt(defaults[year])):!ready?cta(String(c.missing[0]),'Check '+c.missing[0],'scan'):cta('review','Mark reviewed');
 $('actions').innerHTML=`<div class="pair">${act}${bridge?(photos[year]?btn('enter','scan','Enter the amount shown'):''):btn('photo','cam','Add sample photo')}</div><div class="links">${btn('math','','See calculation','',true)} ${!bridge&&!Object.values(photos).some(Boolean)?btn('quick','','Quick estimate','',true):''}${!bridge&&photos[year]?btn('enter','','Edit amount','',true):''}</div>`;
 if(preview!=null)$('actions').insertAdjacentHTML('beforeend','<div class="inside" style="text-align:center">Still needed for review · '+c.missing.join(' / ')+'</div>');
 if(locked)document.querySelectorAll('[data-do]').forEach(b=>{if(!['info','zoom','math'].includes(b.dataset.do)&&!years.includes(+b.dataset.do))b.disabled=true});
 requestAnimationFrame(wire);
}
function wire(){
 document.querySelector('.connector')?.remove();if(innerWidth<=820)return;
 const src=document.querySelector('.evidence')||document.querySelector('.paper');if(!src)return;
 const a=src.getBoundingClientRect(),b=$('y'+year).getBoundingClientRect(),host=$('stage').getBoundingClientRect();
 let x=a.right-host.left,y=(a.top+a.bottom)/2-host.top,end=b.left-host.left,h=(b.top+b.bottom)/2-host.top,m=(end+x)/2;
 $('stage').insertAdjacentHTML('beforeend',`<svg class="connector" width="100%" height="100%" aria-hidden="true"><path class="wire" d="M${x} ${y} C${m} ${y},${m} ${h},${end} ${h}"/><circle cx="${end}" cy="${h}" r="4" fill="#204fde"/></svg>`);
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
 if(f.size>12582912||!/^image\/(jpeg|png|webp)$/.test(f.type))return show('Try another photo','<p>JPEG, PNG or WebP · 12 MB max.</p>');
 loadPhoto(URL.createObjectURL(f),uploadYear);
};
async function command(cmd){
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
  case 'confirm':return edit(defaults[year]);
  case 'sample':return edit(180000);
  case 'zero':return edit(0);
  case 'remove':return edit(null);
  case 'photo':return choose(year);
  case 'upload':return $('upload').click();
  case 'scan':return loadPhoto('sample.jpg',2023);
  case 'quick':return show('Quick estimate','<p>2022–24 · '+promptText+'</p><div class="reviewline"><span>2025</span>$240,000</div><div class="reviewline"><span>2023 · Sample B</span>$0</div>'+paired(cta('preview','Reset to try $0')));
  case 'preview':reset();values[2022]=values[2024]=null;return edit(0);
  case 'sms':return show('Text START · Demo','<p>Text START, not documents.</p>'+cta('start','START','','sms'));
  case 'start':return show('Text START · Demo','<div class="sms" style="width:max-content">START</div><div class="reply">2022–24 · '+promptText+btn('photo','','Open portal','',true)+'</div><p class="inside">Simulated · Never text tax records.</p>');
 }
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-do]');if(b&&!b.disabled)command(b.dataset.do)});
sheet.addEventListener('cancel',()=>{pending=null});
window.addEventListener('resize',()=>requestAnimationFrame(wire));
$('stage').addEventListener('animationend',e=>{if(e.animationName==='page')wire()});
async function init(){
 if(!bridge&&!location.pathname.endsWith('/desk/'))return reset();
 try{
  const list=await bridge.list();
  if(list.length!==4||years.some(y=>!/^data:image\/(?:png|jpeg);base64,[a-zA-Z0-9+/]+=*$/.test(list.find(x=>x.year===y)?.dataUrl)))throw Error();
  reset();photos=Object.fromEntries(list.map(x=>[x.year,x.dataUrl]));render();
 }catch{$('result').textContent='Case unavailable. Check the four photos.'}
}
init();

