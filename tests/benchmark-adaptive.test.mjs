import test from "node:test";
import assert from "node:assert/strict";
import {capabilityEstimate,rankCapability} from "../manager/benchmark-adaptive.mjs";
const now=100*86400000;
const obs=(score,age=0)=>({dimension:"coding",score,observed_at:now-age*86400000});
test("estimates favor recent evidence and reject absent evidence",()=>{
 assert.equal(capabilityEstimate([],"coding",now),null);
 assert.equal(capabilityEstimate([obs(100)],"coding",now).score,66.67);
 assert.ok(capabilityEstimate([obs(100),obs(0,14)],"coding",now).score>50);
});
test("ranking excludes unavailable or exhausted models",()=>{
 const c=(provider,score,remaining,eligible=true)=>({provider,model:"m",remaining,eligible,observations:[obs(score)]});
 assert.deepEqual(rankCapability([c("a",90,0),c("b",80,1),c("c",100,1,false),c("d",50,2)],"coding",now).map(x=>x.provider),["b","d"]);
});
