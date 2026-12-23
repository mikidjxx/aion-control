import {test} from "node:test";
import assert from "node:assert/strict";
import {nextAgent,rankJobs,verifiedRevenue} from "./core.mjs";
test("rotation",()=>{assert.equal(new Set(Array.from({length:5},(_,i)=>nextAgent(i*300000))).size,5);assert.equal(nextAgent(0),nextAgent(1500000));});
test("authorized jobs only and no duplicate submissions",()=>{
const j={id:"a",source:"example",authorized:true,automationAllowed:true,cost:0,rewardUsd:1,minutes:2};
assert.equal(rankJobs([j,j,{...j,id:"b",cost:1},{...j,id:"c",automationAllowed:false}]).length,1);
assert.equal(rankJobs([j],[{jobId:"a",status:"submitted"}]).length,0);
});
test("verified revenue only once",()=>{
const e={status:"paid",verified:true,receiptId:"r",usdMicros:10000};
assert.equal(verifiedRevenue([e,e,{...e,receiptId:"x",verified:false}]),10000);
});
