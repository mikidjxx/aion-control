import {test} from "node:test";
import assert from "node:assert/strict";
import {resilient} from "./resilience.mjs";
test("default cooldown blocks the fourth consecutive attempt after three failures",async()=>{
 let t=0,calls=0;
 const p=resilient({id:"x",complete:async()=>{calls++;throw Error("failure")}},{now:()=>t});
 for(let i=0;i<3;i++)await assert.rejects(p.complete({}),/failure/);
 assert.equal(calls,3);
 await assert.rejects(p.complete({}),/cooling down/);assert.equal(calls,3);
 t=299999;await assert.rejects(p.complete({}),/cooling down/);assert.equal(calls,3);
 t=300000;await assert.rejects(p.complete({}),/failure/);assert.equal(calls,4);
});
test("explicit two-failure threshold remains supported",async()=>{
 let calls=0;
 const p=resilient({id:"x",complete:async()=>{calls++;throw Error("failure")}},{threshold:2,now:()=>0});
 for(let i=0;i<2;i++)await assert.rejects(p.complete({}),/failure/);
 await assert.rejects(p.complete({}),/cooling down/);assert.equal(calls,2);
});
