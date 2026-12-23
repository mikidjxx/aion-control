import test from "node:test";
import assert from "node:assert/strict";
import {executeTask} from "../src/task-executor.mjs";
const policy={platform:"test",verifiedByOwner:true,automationAllowed:true};
const task=(kind,input)=>({id:"test-1",kind,input,platform:"test",upfrontCostMinor:0,rewardMinor:1,currency:"USDC",requiresHumanIdentity:false});
test("deterministic tasks prepare output without submission or credit",()=>{for(const [kind,input,expected] of [["text_statistics","one two\nthree",{characters:13,words:3,lines:2}],["json_canonicalization",'{"z":1,"a":2}',{json:'{"a":2,"z":1}'}],["line_deduplication","a\nb\na",{text:"a\nb",removed:1}]]){const r=executeTask(task(kind,input),policy);assert.equal(r.status,"review_required");assert.deepEqual(r.output,expected);assert.equal(r.submitted,false);assert.equal(r.paid,false)}});
test("permission and malformed input fail closed",()=>{assert.equal(executeTask(task("text_statistics","a"),{}).status,"blocked");assert.equal(executeTask(task("json_canonicalization","{"),policy).status,"failed")});
