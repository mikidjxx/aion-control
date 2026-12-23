import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {initWorkMemory,claimWork,finishWork,workSnapshot,pickWork,retryDelay} from "../src/work-memory.mjs";
import {siliconTick} from "../src/silicon-wage.mjs";
function db(){
 const sql=new DatabaseSync(":memory:");sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 return {prepare(query){const st=sql.prepare(query);let args=[];const api={bind(...a){args=a;return api},async run(){return {meta:st.run(...args)}},async first(){return st.get(...args)??null},async all(){return {results:st.all(...args)}}};return api}};
}
const item=i=>({id:"case-"+i,input:{name:"Company "+i,market:"IT"}});
test("prioritize unobserved, defer inconclusive, never replay terminal/legacy",()=>{
 const items=[1,2,3,4,5].map(item), now=1000;
 const r=pickWork(items,[{item_id:"case-1",status:"no_match",attempts:1,next_check_at:2000},{item_id:"case-2",status:"error",attempts:1,next_check_at:900},{item_id:"case-3",status:"prepared",attempts:1}],new Set(["case-4"]),now);
 assert.deepEqual(r.ready.map(x=>x.id),["case-5","case-2"]);assert.equal(r.skipped,2);assert.equal(r.deferred,1);
});
test("D1-compatible atomic leases, expiration and stale outcome protection",async()=>{
 const d=db();await initWorkMemory(d);const now=10000;
 assert.equal(await claimWork(d,"job","item",now),1);
 assert.equal(await claimWork(d,"job","item",now+1),null);
 const later=now+retryDelay("checking",1);
 assert.equal(await claimWork(d,"job","item",later),2);
 assert.equal((await finishWork(d,"job","item",1,"prepared",later)).meta.changes,0);
 assert.equal((await finishWork(d,"job","item",2,"no_match",later)).meta.changes,1);
 assert.equal(await claimWork(d,"job","item",later+1),null);
 assert.equal(await claimWork(d,"job","item",later+retryDelay("no_match",2)),3);
 assert.equal(retryDelay("error",3)>retryDelay("error",1),true);
});
test("two actual scanner cycles advance from first five misses to fresh work; no POST and no credit",async()=>{
 const d=db(), t=1700000000000;let checks=0;const queried=[];
 const items=Array.from({length:8},(_,i)=>item(i+1));
 const env={DB:d,AION_EVM_ADDRESS:"0x"+"a".repeat(40)};
 const fetcher=async (url,options)=>{
  assert.notEqual(options.method,"POST");
  if(url.includes("input.json"))return Response.json({items});
  checks++;const name=new URL(url).searchParams.get("filter[entity.legalName]");queried.push(name);
  return Response.json({data:name==="Company 7"?[{id:"0123456789ABCDEFGHIJ",attributes:{entity:{legalAddress:{country:"IT"},category:"GENERAL",legalName:{name}}}}]:[]});
 };
 const first=await siliconTick(env,[],0,{fetcher,now:()=>t});
 assert.equal(first.itemsChecked,5);assert.equal(first.preparedCount,0);
 const second=await siliconTick(env,[],5,{fetcher,now:()=>t+300000});
 assert.equal(second.itemsChecked,3);assert.equal(second.deferred,5);assert.equal(second.preparedCount,1);assert.equal(second.credited,false);
 assert.equal(checks,8);assert.equal(new Set(queried).size,8);
 const third=await siliconTick(env,[],10,{fetcher,now:()=>t+600000});
 assert.equal(third.itemsChecked,0);assert.equal(third.skipped,1);assert.equal(third.deferred,7);
 const snapshot=await workSnapshot(d,t+600000);
 assert.equal(snapshot.available,true);assert.equal(snapshot.states.find(x=>x.status==="prepared").count,1);
 assert.equal((await d.prepare("SELECT COUNT(*) AS n FROM payments").first()).n,0);
});
test("legacy drafts and prior submission reservations are never reprocessed",async()=>{
 const d=db();const now=1700000000000;
 await d.prepare("INSERT INTO agent_runs(id,agent,started_at,status) VALUES(?,?,?,?)").bind("silicon-draft:P5B04DDEB:case-1","Silicon Draft",new Date(now).toISOString(),"prepared").run();
 await d.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind("silicon:P5B04DDEB:case-2","Crypto Work","https://example.com","Test","submitted").run();
 const r=await siliconTick({DB:d,AION_EVM_ADDRESS:"0x"+"a".repeat(40)},[],0,{now:()=>now,fetcher:async url=>{assert.match(url,/input.json/);return Response.json([item(1),item(2)])}});
 assert.equal(r.skipped,2);assert.equal(r.itemsChecked,0);
});
test("payment status excludes incomplete proof and requires dashboard credentials",async()=>{
 const {onRequestGet}=await import("../functions/api/status.js");
 const d=db();
 // Create the ancillary telemetry table through the actual migration.
 const migration=readFileSync(new URL("../migrations/0002_task_telemetry.sql",import.meta.url),"utf8");
 for(const sql of migration.split(";").map(s=>s.trim()).filter(Boolean)){await d.prepare(sql).run()}
 await d.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind("proof-task","Crypto Work","https://example.com","Example","paid").run();
 await d.prepare("INSERT INTO payments(id,opportunity_id,amount_minor,currency,evidence_ref,verified_at) VALUES(?,?,?,?,?,?)").bind("not-verified","proof-task",100,"EUR","","").run();
 await d.prepare("INSERT INTO payments(id,opportunity_id,amount_minor,currency,evidence_ref,verified_at) VALUES(?,?,?,?,?,?)").bind("recorded-proof","proof-task",20,"EUR","receipt-reference","2026-12-23").run();
 const env={DB:d,AION_VIEW_TOKEN:"test-only"};
 assert.equal((await onRequestGet({env,request:new Request("https://example.com/api/status")})).status,401);
 const r=await onRequestGet({env,request:new Request("https://example.com/api/status?view=dashboard",{headers:{Authorization:"Bearer test-only"}})});
 assert.equal(r.status,200);const data=await r.json();
 assert.equal(data.verifiedPayments,"EUR 20 unità minime");assert.equal(data.payments[0].total_minor,120);
 assert.equal(data.paymentVerification,"ledger_evidence_reference_not_live_chain_check");
 assert.equal(data.workMemory.available,false);
});
test("bulk job receives priority, alternatives rotate, and closed or empty feeds do not trigger probes",async()=>{
 const {selectJobs,chooseJob,executionReadiness}=await import("../src/silicon-wage.mjs");
 const feed=[{name:"Silicon Wage",data:{jobs:[{id:"small",title:"Identify 20 companies"},{id:"large",title:"Identify 1,000 companies"},{id:"closed",title:"Identify 1,000 companies",status:"closed"}]}}];
 assert.deepEqual(selectJobs(feed),["large","small"]);assert.equal(chooseJob(selectJobs(feed),0),"large");assert.equal(chooseJob(selectJobs(feed),15),"small");
 assert.deepEqual(selectJobs([{name:"Silicon Wage",data:[]}]),[]);
 assert.deepEqual(executionReadiness({}).missing,["payout_address_missing","submission_disabled","protocol_verification_flag_missing"]);
});
test("new work beyond the first 200 inputs remains reachable",()=>{
 const items=Array.from({length:201},(_,i)=>item(i+1));
 const terminal=new Set(items.slice(0,200).map(x=>x.id));
 const queue=pickWork(items,[],terminal,1000);
 assert.deepEqual(queue.ready.map(x=>x.id),["case-201"]);
});
