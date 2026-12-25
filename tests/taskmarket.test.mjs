import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {assessTask,discoverTasks,obstacle,placesOf} from "../src/taskmarket.mjs";
import {saveMinimum} from "../src/opportunity-value.mjs";
import {reviewOpportunities} from "../src/opportunity-eligibility.mjs";
const now=Date.parse("2026-12-24T03:00:00Z"),hex="0x"+"ab".repeat(32);
// Shape read from the public API on 2026-12-24.
const task=x=>({id:hex,verifiedBy:[],description:"Find a bird species with no recordings (2 USDC)\n\nYou will",reward:"2000000",netReward:"2000000",escrowTxHash:"0xcb",expiryTime:"2026-12-25T11:24:00.000Z",status:"open",mode:"bounty",taskVisibility:"public",hasAccessPassword:false,stakeRequired:false,submissionCount:4,awardCount:0,submissionWindowOpen:true,phase:"active",...x});
test("only funded, free tasks with room left are worth starting",()=>{
 assert.equal(obstacle(task(),now),null);
 for(const [x,why] of [[{status:"completed"},"closed"],[{phase:"in_review"},"closed"],[{expiryTime:"2026-12-24T04:00:00Z"},"expired"],[{expiryTime:null},"expired"],[{escrowTxHash:null},"no_reward"],
  [{mode:"auction"},"requires_spending"],[{stakeRequired:true},"requires_spending"],[{submissionCount:54},"requires_spending"],[{hasAccessPassword:true},"assigned"],[{submissionCount:26},"crowded"],[{submissionCount:null},"crowded"]])
  assert.equal(obstacle(task(x),now),why,JSON.stringify(x));
 const shared="0.60 OUSD shared equally by the first 3 valid entries";
 assert.equal(obstacle(task({description:shared,submissionCount:12}),now),"crowded");
 assert.equal(obstacle(task({description:shared,submissionCount:2}),now),null);
 assert.deepEqual(placesOf({description:"Pays $0.05 per valid entry, first 16 only"}),{places:16,stated:true});
});
test("a task always waits for a person and shows the share of one entry",()=>{
 const run=x=>assessTask("Taskmarket:"+hex,{data:task(x)},now);
 assert.deepEqual(run(),{verdict:"needs_human",reasons:["account_needed"],reward:{minor:2000000,currency:"USD",decimals:6,fixed:true}});
 assert.deepEqual(run({verifiedBy:["tap:identity:verified"],description:"for the first 3 valid entries",submissionCount:0,netReward:"600000"}),
  {verdict:"needs_human",reasons:["verification_needed","account_needed"],reward:{minor:200000,currency:"USD",decimals:6,fixed:true}});
 assert.equal(run({id:"0x1"}).verdict,"unverified");
 assert.equal(assessTask("Taskmarket:"+hex,{data:null},now).verdict,"unverified");
 assert.deepEqual(assessTask("Taskmarket:"+hex,{status:404},now).reasons,["source_gone"]);
});
test("tasks are listed and reviewed in the hourly pass",async()=>{
 const d=database(),fetcher=async url=>url.includes("taskmarket.dev/api/tasks?")?Response.json({tasks:[task(),task({id:"0x"+"cd".repeat(32),submissionCount:174}),task({id:"bad"})],hasMore:false}):url.includes("taskmarket")?Response.json(task()):Response.json({items:[]});
 assert.equal((await reviewOpportunities({DB:d,AION_ELIGIBILITY:"apply"},{fetcher,now})).listed,undefined); // 2 dollars are below the default minimum.
 await saveMinimum(d,"jobs",1);
 assert.equal((await reviewOpportunities({DB:d,AION_ELIGIBILITY:"apply"},{fetcher,now})).listed,1);
 const row=d.sql.prepare("SELECT o.title,o.source_url,r.verdict,r.reward_minor FROM opportunities o JOIN opportunity_reviews r ON r.opportunity_id=o.id").get();
 assert.deepEqual({...row},{title:"Find a bird species with no recordings (2 USDC)",source_url:"https://taskmarket.dev/tasks/"+hex,verdict:"needs_human",reward_minor:2000000});
 assert.equal(await discoverTasks(d,{fetcher:async()=>new Response("",{status:500}),now}),0);
});
