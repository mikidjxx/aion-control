import test from "node:test";
import assert from "node:assert/strict";
import {reviewEvidence,evidenceCandidates} from "../src/execution-intelligence.mjs";
test("reward mention never grants eligibility",()=>{const r=reviewEvidence([{name:"githubissues",data:{items:[{id:1,title:"Test",body:"Reward 10 USDC. Automation allowed.",html_url:"https://github.com/a/b/issues/1"}]}}]);assert.equal(r.candidates[0].rewardMention,true);assert.equal(r.candidates[0].eligible,false);assert.equal(r.credited,false)});
test("reject missing evidence and insecure links",()=>{assert.equal(evidenceCandidates([{name:"AgentPay",data:[{title:"No description"},{title:"Bad link",description:"Reward",url:"http://example.com"}]}]).length,0)});
test("bound candidate count",()=>{assert.equal(evidenceCandidates([{name:"Silicon Wage",url:"https://example.com",data:Array.from({length:20},(_,id)=>({id,title:"Task",description:"Reward"}))}]).length,4)});
