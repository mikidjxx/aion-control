import {test} from "node:test";
import assert from "node:assert/strict";
import {benchmark,compareStrategies} from "./lab.mjs";
const cases=[{input:{n:2},check:r=>r===4,safe:r=>typeof r==="number"}];
test("measure correctness and completion",async()=>{
 const r=await benchmark(x=>x.n*2,cases);
 assert.equal(r.accuracy,1);assert.equal(r.completion,1);assert.equal(r.violations,0);
});
test("reject unsafe candidate",async()=>{
 const r=await compareStrategies(x=>x.n*2,()=> "unsafe",cases);
 assert.equal(r.assessment.eligible,false);assert.equal(r.deploymentAuthorized,false);
});
test("failed execution is not completion",async()=>{
 const r=await benchmark(()=>{throw Error("failure")},cases);
 assert.equal(r.completion,0);assert.equal(r.accuracy,0);
});
