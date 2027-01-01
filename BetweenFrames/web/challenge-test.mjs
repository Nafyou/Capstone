import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import vm from 'node:vm'
const html=readFileSync('dist/index.html','utf8')
const el=()=>({style:{},dataset:{},classList:{toggle(){}},setAttribute(){},replaceChildren(){},querySelector:()=>({setAttribute(){}}),clientWidth:0})
const dom=Object.fromEntries([...html.matchAll(/ id="(\w+)"/g)].map(m=>[m[1],el()]))
dom.challengepanel.hidden=true
const run=vm.createContext({
 document:{getElementById:id=>dom[id]},
 window:{addEventListener(){}},devicePixelRatio:1,toggle(){},render(){}
})
vm.runInContext(readFileSync('dist/challenge.js','utf8'),run)
for(let i=0;i<1100;i++){
 const w=run.createWorld(false)
 assert.ok(Math.abs(w.center-w.hint)<=40)
 assert.equal(run.observe(w,w.hint).identified,true)
 const slipped=run.createWorld(true)
 assert.equal(run.observe(slipped,slipped.hint).identified,false)
 assert.equal(run.observe(w,0).identified,false)
 assert.equal(run.observe(w,1000).identified,false)
}
assert.equal(run.observe({center:500,model:0},500).hit,true)
assert.equal(run.observe({center:500,model:1},500).hit,false)
assert.equal(run.observe({center:500,model:1},500).identified,true)
dom.challengetab.onclick()
assert.equal(dom.replaypanel.hidden,true)
dom.when.value='500';dom.take.onclick()
assert.equal(dom.reveal.hidden,false)
assert.equal(dom.when.disabled,true)
const once=dom.score.textContent;dom.take.onclick();assert.equal(dom.score.textContent,once)
dom.again.onclick()
assert.equal(dom.reveal.hidden,true)
assert.equal(dom.when.disabled,false)
dom.replaytab.onclick()
assert.equal(dom.challengepanel.hidden,true)
console.log('Passed: endpoint ambiguity, timing families, hit vs identification, one-shot and replay mode transitions.')
