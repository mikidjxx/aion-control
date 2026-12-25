import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import worker,{POOL_MINUTES} from "../src/worker.mjs";
import {activeFocus,poolsOn} from "../src/focus.mjs";
import {onRequestPost} from "../functions/api/focus.js";
import {POOL_CRON} from "../src/pool-finder.mjs";
import {radarTick} from "../src/rewards-radar.mjs";
import {database} from "./helpers/d1.mjs";
test("with the switch off no pool round starts, and only the pool part of a task is lost",async()=>{
 assert.equal(poolsOn({}),true);assert.equal(poolsOn({AION_POOL_SEARCH:"false"}),false);
 assert.deepEqual(["pools","all","paid_work","paused"].map(f=>activeFocus(f,{AION_POOL_SEARCH:"false"})),["paid_work","paid_work","paid_work","paused"]);
 assert.equal(activeFocus("all",{}),"all");
 const DB=database(),count=()=>DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs WHERE id LIKE '%pools%'").get().n,real=globalThis.fetch;
 globalThis.fetch=async()=>{throw Error("offline")};
 try{
  const at=m=>Date.UTC(2026,11,25,20,m);
  for(const m of POOL_MINUTES)await worker.scheduled({cron:POOL_CRON,scheduledTime:at(m)},{DB,AION_POOL_SEARCH:"false"});
  assert.equal(count(),0);
  await worker.scheduled({cron:POOL_CRON,scheduledTime:at(POOL_MINUTES[0]+5)},{DB});
  assert.equal(count(),1,"without the setting the same clock starts a round");
 }finally{globalThis.fetch=real}
});
test("with the switch off the radar leaves faucets and airdrops alone",async()=>{
 const DB=database(),asked=[];
 for(let i=0;i<15;i++)await radarTick({DB,AION_POOL_SEARCH:"false"},Date.UTC(2026,11,25,20)+i*300000,{fetcher:async u=>{asked.push(decodeURIComponent(u));return Response.json({items:[],hits:[]})}});
 assert.ok(asked.length);assert.ok(!asked.some(u=>/faucet|airdrop|giveaway|gasless|quest reward|mining pool/i.test(u)));
});
test("the pool task cannot be chosen while the search is off",async()=>{
 const post=(focus,flag)=>onRequestPost({env:{DB:database(),AION_VIEW_TOKEN:"t",AION_POOL_SEARCH:flag},request:new Request("https://a.b/api/focus",{method:"POST",headers:{Authorization:"Bearer t"},body:JSON.stringify({focus})})});
 assert.equal((await post("pools","false")).status,409);assert.equal((await post("all","false")).status,200);assert.equal((await post("pools","true")).status,200);
});
test("the published setting keeps the search off",()=>{
 assert.match(fs.readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8"),/"AION_POOL_SEARCH": "false"/);
});
