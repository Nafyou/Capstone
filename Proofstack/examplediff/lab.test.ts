import assert from "node:assert/strict";
import {test} from "node:test";
import {execFileSync} from "node:child_process";
import {before,after,valid,simulator,check,decision,page} from "./lab.ts";
test("numeric subset unchanged",()=>{
 for(const x of [0,1,2,100])assert.equal(valid(before,x)&&valid(after,x),true);
 for(const x of [-1,0.1,"0",null])assert.equal(valid(before,x)||valid(after,x),false);
});
test("same example diverges observably",()=>{
 assert.deepEqual(simulator(0,"zero-empty"),[]);
 assert.equal(simulator(0,"zero-unlimited").length,5);
 assert.deepEqual(check("zero-empty"),[]);
 assert.deepEqual(check("zero-unlimited"),[{limit:0,expected:0,actual:5}]);
});
test("positive limits don't drift",()=>assert.deepEqual(simulator(2,"zero-empty"),simulator(2,"zero-unlimited")));
test("doc reviewer shows exact change",()=>{
 assert.equal(page().shape,"PASS");
 assert.equal(page().evidence.length,1);
 assert.notEqual(page().old,page().latest)
});
test("independent cap guard blocks action",()=>{
 const i={max:2,allowUnlimited:false};
 assert.match(decision(0,"zero-unlimited",i),/^BLOCK/);
 assert.match(decision(3,"zero-empty",i),/^BLOCK/);
 assert.match(decision(-1,"zero-empty",i),/^BLOCK/);
 assert.equal(decision(0,"zero-empty",i),"ALLOW");
 assert.equal(decision(2,undefined,i),"ALLOW")
});
test("counterexample owner explicitly wants unlimited",()=>{
 assert.equal(decision(0,undefined,{max:5,allowUnlimited:true}),"HOLD policy unknown");
 assert.equal(decision(0,"zero-unlimited",{max:5,allowUnlimited:true}),"ALLOW");
 assert.match(decision(0,"zero-unlimited",{max:2,allowUnlimited:true}),/^BLOCK/)
});
test("actual CLI transcript",()=>{
 const out=execFileSync(process.execPath,["lab.ts"],{encoding:"utf8"});
 assert.match(out,/true true/);assert.match(out,/HOLD policy unknown/);assert.match(out,/BLOCK unintended unlimited/)
});

