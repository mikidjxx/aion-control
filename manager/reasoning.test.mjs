import {test} from "node:test";
import assert from "node:assert/strict";
import {reason} from "./reasoning.mjs";
const provider=id=>({id,zeroCostVerified:true,complete:async({role})=>role+" output"});
test("independent review and revision",async()=>{
 const r=await reason("Analyze public task",[provider("a"),provider("b")]);
 assert.equal(r.status,"reviewed_proposal");
 assert.notEqual(r.trace.find(t=>t.role==="solver").provider,r.trace.find(t=>t.role==="reviewer").provider);
 assert.equal(r.calls,4);
});
test("no paid or unverified provider",async()=>{
 const r=await reason("Task",[{...provider("a"),zeroCostVerified:false}]);
 assert.equal(r.status,"unavailable");assert.equal(r.calls,0);
});
test("no false independent review",async()=>{
 const r=await reason("Task",[provider("a")]);assert.equal(r.status,"unreviewed");
});
test("bounded attempts",async()=>{
 const r=await reason("Task",[{...provider("a"),complete:async()=>{throw Error("rate limit")}},provider("b")],{maxCalls:2});
 assert.ok(r.calls<=2);
});
