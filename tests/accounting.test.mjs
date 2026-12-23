import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import worker from "../src/worker.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {observeQuota} from "../manager/quota-observer.mjs";
import {inventory,ranked} from "../manager/accounting.mjs";
import {importDocs} from "../manager/documentation.mjs";
import {reserveProvider,wrapProvider} from "../manager/provider-quota.mjs";
import {localProviders} from "../manager/local-provider.mjs";
async function fixture(){
 const sql=new DatabaseSync(":memory:");
 const DB={prepare(q){
  const stmt=sql.prepare(q);let params=[];
  return {bind(...args){params=args;return this},run:()=>({meta:stmt.run(...params)}),first:()=>stmt.get(...params),all:()=>({results:stmt.all(...params)})};
 },batch:items=>items.map(i=>i.run())};
 const env={DB,AION_D1_ROUTING:"yes",AION_VIEW_TOKEN:"private-test",OPENROUTER_API_KEY:"secret-test"};
 await ensureInfrastructure(DB);
 await syncIntegrationKnowledge(DB);
 await observeQuota(env,Date.now(),async()=>({status:"observed",used:48,limit:50,remaining:2}));
 return {sql,env,DB,enable:()=>sql.exec(`UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1;
 INSERT INTO ai_provider_limits SELECT provider,50,5,1,'test','test' FROM ai_infrastructure`)};
}
test("authenticated Worker route, 18 entries, repeatable bootstrap, no secrets",async()=>{
 const {env,DB}=await fixture();
 await ensureInfrastructure(DB);await syncIntegrationKnowledge(DB);
 const req=token=>worker.fetch(new Request("https://example.org/api/infrastructure",{headers:{Authorization:"Bearer "+token}}),env,{waitUntil(){}});
 assert.equal((await req("bad")).status,401);
 const r=await req(env.AION_VIEW_TOKEN);
 assert.equal(r.status,200);
 const snapshot=await r.json();
 assert.equal(snapshot.catalogued,18);assert.equal(snapshot.eligible,0);
 assert.equal(snapshot.providers.filter(p=>p.infrastructure_type==="local").length,6);
 assert.ok(snapshot.providers.every(p=>p.adapter_path&&p.tokens===null));
 assert.ok(!JSON.stringify(snapshot).includes("-test"));
 assert.equal(await reserveProvider(env,"openrouter"),false);
});
test("atomic account and minute ceilings with stale observation rejection",async()=>{
 const {env,DB,enable}=await fixture();enable();
 const now=Date.now();
 for(const [name,max] of [["openrouter",2],["groq",5]]){
  const results=await Promise.all(Array.from({length:25},()=>reserveProvider(env,name,now)));
  assert.equal(results.filter(Boolean).length,max);
  assert.ok(!(await ranked(DB)).includes(name));
 }
 assert.equal(await reserveProvider(env,"openrouter",now+700000),false);
 assert.equal(await reserveProvider(env,"groq",now+700000),true);
});
test("all 18 routes account successes and failures, measured zero differs from null",async()=>{
 const {env,DB,enable}=await fixture();enable();
 for(const p of await inventory(DB)){
  const run=wrapProvider(env,{id:p.provider+":mock",complete:async({measure,fail})=>{
   if(fail)throw Error("test");
   measure({prompt_tokens:2,completion_tokens:3,neurons:0});return "result";
  }});
  await run.complete({});await assert.rejects(run.complete({fail:true}),/test/);
 }
 const rows=await inventory(DB);
 assert.equal(rows.length,18);
 for(const p of rows)assert.deepEqual([p.used,p.ok,p.failed,p.measured,p.tokens,p.neurons,p.successful_calls,p.failed_calls],[2,1,1,1,5,0,1,1]);
 assert.ok((await inventory(DB,Date.now()+86400000)).every(p=>!p.used&&!p.ok&&p.tokens===null));
});
test("OpenAPI imports only typed metadata, new providers remain disabled",async()=>{
 const {DB}=await fixture();
 const raw=JSON.stringify({demo:{openapi:"3.1.0",servers:[{url:"https://invalid.invalid"}],paths:{"/chat/completions":{post:{responses:{200:{headers:{"X-RateLimit-Remaining":{},"x-secret":{}}}}}}}}});
 for(const value of [raw,raw,"broken"])await importDocs(DB,value,Date.now());
 await syncIntegrationKnowledge(DB);
 const rows=await inventory(DB);assert.equal(rows.length,19);
 const p=rows.find(p=>p.provider==="demo");
 assert.equal(p.enabled,0);assert.equal(p.quota_hint,"X-RateLimit-Remaining");assert.equal(p.eligible,false);
});
test("local engines use explicit service bindings and report usage",async()=>{
 const {env,enable,DB}=await fixture();enable();
 Object.assign(env,{AION_OLLAMA_MODEL:"mock",AION_OLLAMA_HOST:{fetch:async()=>Response.json({usage:{total_tokens:7},choices:[{message:{content:"ok"}}]})}});
 assert.equal(localProviders(env).length,0);
 env.AION_OLLAMA_ZERO_SPEND=env.AION_OLLAMA_COMPATIBILITY="confirmed";
 assert.equal(await wrapProvider(env,localProviders(env)[0]).complete({input:"public"}),"ok");
 assert.equal((await inventory(DB)).find(p=>p.provider==="ollama").tokens,7);
});
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
test("dashboard, accounting and manager render the same inventory",async()=>{
 const {env}=await fixture();
 const response=await worker.fetch(new Request("https://example.org/api/infrastructure",{headers:{Authorization:"Bearer "+env.AION_VIEW_TOKEN}}),env,{waitUntil(){}});
 const infrastructure=await response.json();
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0];
 new Function(script);
 const data={infrastructure,proof:[],payments:[],totals:[],runs:[],history:[],tasks:[],recent:[],opportunities:[],radar:[]};
 const views=runInNewContext(script.split("document.addEventListener('click'")[0]+"\nd=data;[infrastructurePanel(),wallet(),managerPage()]",{data,matchMedia:()=>({matches:false})});
 for(const view of views)assert.match(view,/Contabilità IA/);
 assert.equal(views[0].split('data-key="engine-').length-1,18);
 assert.ok(!views[0].includes("undefined"));
});
test("costs need evidence and never disclose its reference",async()=>{
 const {sql,DB}=await fixture();
 const stmt=sql.prepare("INSERT INTO ai_daily_costs VALUES('groq',?,'EUR',0,?)");
 const day=new Date().toISOString().slice(0,10);
 assert.throws(()=>stmt.run(day,""));
 stmt.run(day,"private-invoice");
 const rows=await inventory(DB);
 assert.equal(rows.find(p=>p.provider==="groq").amount_micros,0);
 assert.equal(rows.find(p=>p.provider==="ollama").amount_micros,null);
 assert.ok(!JSON.stringify(rows).includes("private-invoice"));
});

import {scheduledCycle,configuredProviders} from "../manager/scheduled-runtime.mjs";
import {readiness} from "../manager/routes.mjs";
test("18 configured routes distinguish permission, availability and observed success",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();
 Object.assign(env,{AION_SCHEDULER_ENABLED:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_HORDE_ENABLED:"true",
  AI:{run(){}},AION_EDGE_MODEL:"@cf/test",AION_EDGE_ZERO_SPEND:"confirmed"});
 for(const {provider:n} of await inventory(DB)){
  if(n==="cloudflare"||n==="ai_horde")continue;
  const k="AION_"+n.toUpperCase();
  env[k+"_KEY"]="secret-test";env[k+"_HOST"]={fetch(){}};
  env[k+"_MODEL"]=n==="openrouter"?"openrouter/free":"mock";
  env[k+"_ZERO_SPEND"]=env[k+"_COMPATIBILITY"]="confirmed";
 }
 const inspect=async()=>readiness(env,await inventory(DB));
 assert.deepEqual(await inspect(),{ready:18,successfulToday:0,managerIssues:[],routingActive:true});
 env.AION_EDGE_MODEL="invalid";
 assert.equal((await inspect()).ready,17);
 env.AION_OPENROUTER_KEY="different";
 assert.equal((await inspect()).ready,16);
 assert.ok(!configuredProviders(env).some(p=>p.id.startsWith("openrouter:")));
 env.AION_OPENROUTER_FREE_VERIFIED="true";
 assert.equal((await inspect()).ready,17);
 sql.exec("UPDATE ai_provider_limits SET evidence_ref=' ' WHERE provider='groq'");
 assert.equal((await inspect()).ready,16);
 env.AION_PAUSED="true";
 assert.equal((await inspect()).ready,0);
 assert.equal((await scheduledCycle(env,Date.now())).status,"paused");
});
test("pool can operate independently of manager quorum",async()=>{
 const {env,enable,DB}=await fixture();enable();
 env.GROQ_API_KEY="secret-test";env.AION_GROQ_FREE_VERIFIED="true";
 const rows=await inventory(DB);
 assert.equal(readiness(env,rows).ready,1);
 assert.deepEqual(rows.find(p=>p.ready).routes,["Pool"]);
 assert.ok(rows.every(p=>p.ready||p.blocks.length));
});
test("control room highlights blockers and keeps weekly totals across filters",async()=>{
 const {env,sql}=await fixture();
 sql.exec("INSERT INTO ai_daily_usage VALUES('groq',date('now'),1,2,123,0,1),('gemini',date('now'),3,0,NULL,NULL,0),('groq',date('now','-7 days'),10,0,NULL,NULL,0)");
 const response=await worker.fetch(new Request("https://example.org/api/infrastructure",{headers:{Authorization:"Bearer "+env.AION_VIEW_TOKEN}}),env,{waitUntil(){}});
 const infrastructure=await response.json();
 assert.equal(infrastructure.week.length,1);
 assert.equal(infrastructure.week[0].ok,4);
 assert.equal(infrastructure.week[0].failed,2);
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0];
 const [room,errors,hosts]=runInNewContext(script.split("document.addEventListener('click'")[0]+"\nd={infrastructure};engineFilter='errors';let errors=infrastructurePanel();engineFilter='hosts';[controlRoom(),errors,infrastructurePanel()]",{infrastructure,matchMedia:()=>({matches:false})});
 assert.match(room,/Scheduler del manager disattivato/);
 assert.equal(errors.split('data-key="engine-').length-1,1);
 assert.equal(hosts.split('data-key="engine-').length-1,6);
 assert.match(hosts,/123/);
});
