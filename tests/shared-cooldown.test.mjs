import test from "node:test";
import assert from "node:assert/strict";
import {retryDeadline,collectCooldowns} from "../src/source-cooldown.mjs";
import {trainSourcePolicy} from "../src/continuous-learning.mjs";
import {research} from "../src/knowledge.mjs";
import {chooseAgent} from "../src/fleet-manager.mjs";
const now=1700000000000;
test("provider limits are respected; ordinary authorization failure is not a quota signal",()=>{
 assert.equal(retryDeadline(new Response("",{status:403}),now),null);
 assert.equal(retryDeadline(new Response("",{status:429,headers:{"Retry-After":"1200"}}),now),now+1200000);
 assert.equal(retryDeadline(new Response("",{status:429}),now),now+3600000);
});
test("a rate limit from another agent suppresses both GitHub aliases and can expire",()=>{
 const shared=[{agent:"Crypto Work",started_at:new Date(now).toISOString(),sources:[{source:"githubissues",ok:false,retryAt:now+3600000}]}];
 const plan=trainSourcePolicy("Test & Earn",["github","hackernews"],[],shared,0,now);
 assert.deepEqual(plan.blockedSources.map(x=>x.source).sort(),["github","githubissues"]);
 assert.equal(plan.selected.some(x=>x.startsWith("github")),false);
 assert.deepEqual(collectCooldowns(shared,now+3600000),{});
});
test("rate limit within a scan prevents request to related alias",async()=>{
 let calls=0;const r=await research("query",["githubissues","github"],{now:()=>now,fetcher:async()=>{calls++;return new Response("",{status:429})}});
 assert.equal(calls,1);assert.equal(r[0].status,429);assert.equal(r[1].skipped,true);assert.equal(r[1].retryAt,r[0].retryAt);
});
test("busy agents do not start a duplicate cycle",()=>{
 const jobs=[["A"],["B"]],rows=jobs.map(([agent])=>({agent,status:"running",started_at:new Date(now-60000).toISOString()}));
 const p=chooseAgent(jobs,rows,[],null,now,0);assert.equal(p.index,null);assert.equal(p.reason,"all_agents_busy");
 const later=chooseAgent(jobs,rows,[],null,now+11*60000,0);assert.notEqual(later.index,null);
});
