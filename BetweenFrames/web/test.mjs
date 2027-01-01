import assert from 'node:assert/strict'
import vm from 'node:vm'
import {readFileSync} from 'node:fs'
const html=readFileSync('dist/index.html','utf8')
const el=()=>({style:{},dataset:{},classList:{toggle(){}},setAttribute(){},replaceChildren(){},querySelector:()=>({setAttribute(){}})})
const dom=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],el()]))
dom.bend.value='0'
const rates=[1,2,10].map(rate=>({...el(),dataset:{rate:String(rate)}}))
const presets=[31,32].map(bend=>({...el(),dataset:{bend:String(bend)}}))
const run=vm.createContext({
 document:{getElementById:id=>dom[id],querySelectorAll:s=>s==='canvas'?[el(),el()]:s==='[data-bend]'?presets:rates,createElement:el},
 devicePixelRatio:3,window:{addEventListener(){}},matchMedia:()=>({matches:true}),performance,requestAnimationFrame(){}
})
vm.runInContext(readFileSync('dist/app.js','utf8'),run)
assert.equal(dom.pairs.textContent,'480')
assert.match(dom.verdict.innerHTML,/identical/)
rates[1].onclick()
assert.match(dom.verdict.innerHTML,/1 of 3/)
rates[2].onclick()
assert.match(dom.verdict.innerHTML,/5 of 11/)
for(const ms of [0,235,236,500,764,765,1000]){
 dom.time.value=String(ms);dom.time.oninput()
 assert.equal(dom.pairs.textContent,ms>=236&&ms<=764?'480':'0')
}
for(const [idx,expected] of [[0,'480'],[1,'0']]){
 presets[idx].onclick()
 assert.equal(dom.stamp.textContent,'500 ms')
 assert.equal(dom.pairs.textContent,expected)
}
for(let pct=0;pct<=100;pct++){
 let min=Infinity
 for(let ms=0;ms<=1000;ms++){
  const spacing=Math.hypot(...run.pose(ms/1000,pct/100))
  min=Math.min(min,spacing)
  if(ms===0||ms===1000)assert.ok(Math.abs(spacing-1)<1e-12)
 }
 assert.ok(Math.abs(min-((1-pct/100)/Math.SQRT2+pct/100))<1e-12)
 assert.equal(min<=.8,pct<=31)
}
console.log('Passed: scrub, sample rates, presets, and 101,101 spacing checks (mock DOM).')
