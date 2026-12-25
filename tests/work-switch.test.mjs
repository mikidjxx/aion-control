import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import worker from "../src/worker.mjs";
import {plannedFocus,workOn} from "../src/focus.mjs";
import {POOL_CRON} from "../src/pool-finder.mjs";
import {PLACE_MINUTES} from "../src/work-places.mjs";
import {SCOUT_MINUTES} from "../src/work-scout.mjs";
import {reviewOpportunities} from "../src/opportunity-eligibility.mjs";
import {RADAR_CRON} from "../src/rewards-radar.mjs";
import {findFaults} from "../src/self-care.mjs";
import {tick} from "../src/scheduler.mjs";
import {teamPlan} from "../manager/team-plan.mjs";
import {database} from "./helpers/d1.mjs";
const off={AION_WORK_SEARCH:"false",AION_POOL_SEARCH:"false"};
const offline=async(answer,run)=>{const real=globalThis.fetch,asked=[];globalThis.fetch=async u=>{asked.push(String(u?.url??u));return answer(String(u?.url??u))};try{await run();return asked}finally{globalThis.fetch=real}};
test("with the switch off no site is searched or read, and the same minutes do it when it is on",async()=>{
 assert.equal(workOn({}),true);assert.equal(workOn(off),false);
 const run=env=>offline(()=>Response.json({results:[]}),async()=>{const DB=database();for(const m of [...PLACE_MINUTES,...SCOUT_MINUTES])await worker.scheduled({cron:POOL_CRON,scheduledTime:Date.UTC(2026,11,25,20,m)},{DB,...env})});
 assert.deepEqual(await run(off),[]);
 assert.ok((await run({AION_POOL_SEARCH:"false"})).length);
});
test("with the switch off no offer is reviewed, planned or added",async()=>{
 const never=async()=>{throw Error("no request expected")};
 assert.equal((await reviewOpportunities({DB:database(),AION_ELIGIBILITY:"apply",...off},{fetcher:never})).status,"disabled");
 assert.equal((await teamPlan({db:null,env:off,providers:[],slot:1})).status,"no_eligible_opportunity");
 const issue={id:7,number:7,state:"open",title:"Paid bounty: translate docs 50 USDC",body:"Reward 50 USDC",html_url:"https://github.com/acme/docs/issues/7",repository_url:"https://api.github.com/repos/acme/docs",created_at:"2026-12-25T00:00:00Z",labels:[],comments:0,user:{login:"acme"}};
 const added=async env=>{const DB=database();await offline(u=>u.includes("api.github.com/search/issues")?Response.json({total_count:1,items:[issue]}):Response.json({}),()=>tick({DB,...env},Date.UTC(2026,11,25,20),{agentIndex:0}));
  assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs WHERE status='research_complete' AND id LIKE 'cron-%'").get().n,1);
  return DB.sql.prepare("SELECT COUNT(*) n FROM opportunities").get().n};
 assert.equal(await added(off),0);assert.ok(await added({})>0);
});
test("with the switch off a session goes straight to the study, and the radar and its fault stay quiet",async()=>{
 const DB=database(),asked=await offline(()=>Response.json({}),()=>tick({DB,...off},Date.UTC(2026,11,25,20),{agentIndex:1}));
 assert.deepEqual(asked,[]);
 const run=JSON.parse(DB.sql.prepare("SELECT summary FROM agent_runs WHERE id LIKE 'cron-%'").get().summary);
 assert.equal(run.focus,"studio");assert.ok(run.study);
 const radar=async env=>{const DB=database();await offline(()=>Response.json({items:[],hits:[]}),()=>worker.scheduled({cron:RADAR_CRON,scheduledTime:Date.UTC(2026,11,25,20,7)},{DB,...env}));return DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs WHERE id LIKE 'radar-%'").get().n};
 assert.equal(await radar(off),0);assert.equal(await radar({AION_WORK_SEARCH:"false"}),1);
 const faults=radar=>findFaults({jobs:[{job:"agents",runs:9}],engines:[]},{focus:"paid_work",limited:false,radar}).length;
 assert.equal(faults(false),0);assert.equal(faults(true),1);
});
test("goals are set only for searches that are on",()=>{
 assert.deepEqual(["all","paid_work","pools","paused"].map(f=>plannedFocus(f,off)),["none","none","none","paused"]);
 assert.deepEqual(["all","paid_work"].map(f=>plannedFocus(f,{AION_WORK_SEARCH:"false"})),["pools","none"]);
 assert.equal(plannedFocus("all",{}),"all");
});
test("the published setting keeps the search off",()=>{
 assert.match(fs.readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8"),/"AION_WORK_SEARCH": "false"/);
});
