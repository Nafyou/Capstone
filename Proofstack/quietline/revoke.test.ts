import {test} from "node:test";
import assert from "node:assert/strict";
import {runRace} from "./revoke.ts";
test("start-only releases every revoked waiter; unrelated tenant succeeds",async()=>{
 const r=await runRace("start-only",64);
 assert.equal(r.wronglyReleased,64);assert.equal(r.revokedDenied,0);assert.equal(r.retainedAccepted,64);assert.equal(r.upstream,2);assert.equal(r.joined,126);assert.equal(r.freshDenied,true)
});
test("delivery guard refuses all revoked waiters, other scope unaffected",async()=>{
 const r=await runRace("delivery-guard",64);
 assert.equal(r.wronglyReleased,0);assert.equal(r.revokedDenied,64);assert.equal(r.retainedAccepted,64);assert.equal(r.upstream,2);assert.equal(r.joined,126);assert.equal(r.freshDenied,true)
});
