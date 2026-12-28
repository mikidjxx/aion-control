import test from "node:test";
import assert from "node:assert/strict";
import {collaborate} from "../manager/complementary.mjs";
const engine=(id,complete)=>({id,enabled:true,zeroCostVerified:true,complete});
test("quota-ineligible engines do not consume the inference attempt budget",async()=>{
 const denied=Array.from({length:5},(_,i)=>engine("denied"+i+":m",()=>{throw Error("Provider quota unavailable")}));
 const live=engine("live:m",async()=> "draft");
 const result=await collaborate("Task",[...denied,live],{cascade:true,maxCalls:1});
 assert.equal(result.final,"draft");assert.equal(result.calls,1);
 assert.equal(result.status,"review_incomplete");assert.equal(result.critic,null);
});
test("single available engine produces a draft without falsely self-verifying",async()=>{
 let calls=0;
 const r=await collaborate("Task",[engine("a:m",async()=>{calls++;return "draft"})],{cascade:true});
 assert.equal(calls,1);assert.equal(r.status,"review_incomplete");assert.equal(r.critic,null);assert.equal(r.final,"draft");
});
