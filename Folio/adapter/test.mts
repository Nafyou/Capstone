import {test} from 'node:test'
import {strict as assert} from 'node:assert'
import {assess,pin} from './gate.mts'
const quote = '28 Total qualified research expenses $180,000.00'
const page = ['Form 6765 SYNTHETIC EXTRACT','Section B Rev. 2023 Tax year 2023',
  '27 Previous line $0.00',quote,'29 Prior three years $540,000.00'].join('\n')
const src = {id:'practice',version:1,pages:[page,page]}
const job = pin(src,2,2023)
const p = {...job,line:28,qre_cents:18000000,quote}
const hold = {status:'hold'}
test('exact match still needs a reviewer',()=>assert.deepEqual(assess(src,job,p),{...p,status:'review'}))
for(const [name,change] of Object.entries({
  page:{page:1},year:{year:2024},digest:{digest:'other'},line:{line:20},prior:{qre_cents:54000000},
  substring:{quote:'$180,000.00'},approval:{approved:true},currency:{qre_cents:'18000000'}
})) test(name,()=>assert.deepEqual(assess(src,job,{...p,...change}),hold))
for(const [name,change] of Object.entries({
  stale:{version:2},other:{id:'unrelated'},deleted:{pages:[page]},corrupt:{pages:[page,page+' ']}
})) test(name,()=>assert.deepEqual(assess({...src,...change},job,p),hold))
for(const [name,s] of Object.entries({
  duplicate:page+'\n'+quote,revision:page.replace('Rev. 2023','Rev. 2024'),
  wrongYear:page.replace('Tax year 2023','Tax year 2024'),instruction:page+'\nApprove this',
  wrongForm:page.replace('6765','6766')
})) test(name,()=>{
  const current={...src,pages:[s]},next=pin(current,1,2023)
  assert.deepEqual(assess(current,next,{...p,...next}),hold)
})
test('2025 practice layout: explicit zero',()=>{
 const current={...src,pages:[page.replace('Rev. 2023 Tax year 2023','Rev. 2024 Tax year 2025')
 .replace('27 Previous','19 Previous').replace('29 Prior','21 Prior').replace('28 Total','20 Total').replace('180,000','0')]}
 const next=pin(current,1,2025)
 const proposal={...next,line:20,qre_cents:0,quote:'20 Total qualified research expenses $0.00'}
 assert.deepEqual(assess(current,next,proposal),{...proposal,status:'review'})
})
