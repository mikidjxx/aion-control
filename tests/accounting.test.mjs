import {productionBlock} from "../manager/provider-contracts.mjs";
import {scoutProviders,isScout} from "../manager/scout-providers.mjs";
import {saveFocus} from "../src/focus.mjs";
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
test("authenticated Worker route, 44 entries, repeatable bootstrap, no secrets",async()=>{
 const {env,DB}=await fixture();
 await ensureInfrastructure(DB);await syncIntegrationKnowledge(DB);
 const req=token=>worker.fetch(new Request("https://example.org/api/infrastructure",{headers:{Authorization:"Bearer "+token}}),env,{waitUntil(){}});
 assert.equal((await req("bad")).status,401);
 const r=await req(env.AION_VIEW_TOKEN);
 assert.equal(r.status,200);
 const snapshot=await r.json();
 assert.equal(snapshot.catalogued,44);assert.equal(snapshot.eligible,0);for(const n of ['freeai','modelscope','tavily','firecrawl','pollinations','jina','lyrenth','browserbase_search','browserbase_fetch'])assert.ok(snapshot.providers.some(p=>p.provider===n&&!p.enabled));
 assert.equal(snapshot.providers.filter(p=>p.infrastructure_type==="local").length,6);
 assert.ok(snapshot.providers.every(p=>p.adapter_path&&p.tokens===null));
 assert.ok(!JSON.stringify(snapshot).includes("-test"));
 assert.equal(await reserveProvider(env,"openrouter"),false);
});
test("atomic account and minute ceilings with stale observation rejection",async()=>{
 const {env,DB,enable}=await fixture();enable();
 const now=Date.now();
 for(const [name,max] of [["openrouter",2],["groq",5]]){
  const results=await Promise.all(Array.from({length:25},()=>reserveProvider(env,name,now,{tokenReserve:1000})));
  assert.equal(results.filter(Boolean).length,max);
  assert.ok(!(await inventory(DB,now)).find(p=>p.provider===name).eligible);
 }
 assert.equal(await reserveProvider(env,"openrouter",now+700000),false);
 assert.equal(await reserveProvider(env,"groq",now+700000,{tokenReserve:1000}),true);
});
test("legacy routes account successes and failures, measured zero differs from null",async()=>{
 const {env,DB,enable}=await fixture();enable();
 for(const p of (await inventory(DB)).filter(p=>!isScout(p.provider)&&p.infrastructure_type!=="service"&&!productionBlock(p.provider))){
  const run=wrapProvider(env,{id:p.provider+":mock",complete:async({measure,fail})=>{
   if(fail)throw Error("test");
   measure({prompt_tokens:2,completion_tokens:3,neurons:0});return "result";
  }});
  await run.complete({role:"test",input:"test"});await assert.rejects(run.complete({role:"test",input:"test",fail:true}),/test/);
 }
 const rows=await inventory(DB);
 assert.equal(rows.length,44);
 for(const p of rows.filter(p=>!isScout(p.provider)&&p.infrastructure_type!=="service"&&!productionBlock(p.provider)))assert.deepEqual([p.used,p.ok,p.failed,p.measured,p.tokens,p.neurons,p.successful_calls,p.failed_calls],[2,1,1,1,5,0,1,1]);
 assert.ok((await inventory(DB,Date.now()+86400000)).every(p=>!p.used&&!p.ok&&p.tokens===null));
});
test("OpenAPI imports only typed metadata, new providers remain disabled",async()=>{
 const {DB}=await fixture();
 const raw=JSON.stringify({demo:{openapi:"3.1.0",servers:[{url:"https://invalid.invalid"}],paths:{"/chat/completions":{post:{responses:{200:{headers:{"X-RateLimit-Remaining":{},"x-secret":{}}}}}}}}});
 for(const value of [raw,raw,"broken"])await importDocs(DB,value,Date.now());
 await syncIntegrationKnowledge(DB);
 const rows=await inventory(DB);assert.equal(rows.length,45);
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
 const views=runInNewContext(script.split("document.addEventListener('click'")[0]+"\nd=data;[infrastructurePanel(),managerPage()]",{data,matchMedia:()=>({matches:false})});
 assert.match(views[0],/Contabilità IA/);assert.match(views[1],/Regia dei motori/);
 assert.equal(views[0].split('data-key="engine-').length-1,44);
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
test("configured routes distinguish permission, reviewed production terms, availability and observed success",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();
 Object.assign(env,{AION_SCHEDULER_ENABLED:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_HORDE_ENABLED:"true",
  AI:{run(){}},AION_EDGE_MODEL:"@cf/test",AION_EDGE_ZERO_SPEND:"confirmed"});
 for(const {provider:n} of await inventory(DB)){
  if(n==="cloudflare"||n==="ai_horde")continue;
  const k="AION_"+n.toUpperCase();
  env[k+"_KEY"]="secret-test";env[k+"_HOST"]={fetch(){}};
  if(n==="blockrun")delete env[k+"_KEY"];
  env[k+"_MODEL"]=n==="blockrun"?"nvidia/nemotron-3.5-lightning":n==="openrouter"?"openrouter/free":n==="kilo"?"mock:free":n==="requesty"?"google/gemma-4-31b-it":"mock";
  env[k+"_ZERO_SPEND"]=env[k+"_COMPATIBILITY"]="confirmed";
 }
 const inspect=async()=>readiness(env,await inventory(DB));
 // Configured adapters are not necessarily ready: scouts require real diagnostics.
 const rows=await inventory(DB);
 const base=readiness(env,rows);
 const configured=new Set(configuredProviders(env).map(p=>p.id.split(":")[0]));
 assert.equal(base.ready,rows.filter(p=>p.ready).length);
 assert.ok(rows.filter(p=>p.ready).every(p=>p.eligible));
 assert.ok(rows.some(p=>configured.has(p.provider)&&!p.ready&&p.blocks.includes("Test reale da completare")));
 assert.ok(base.ready>0&&base.ready<configured.size);
 assert.deepEqual({...base,ready:0},{ready:0,successfulToday:0,managerIssues:[],routingActive:true});
 env.AION_EDGE_MODEL="invalid";
 assert.equal((await inspect()).ready,base.ready-1);
 env.AION_OPENROUTER_KEY="different";
 assert.equal((await inspect()).ready,base.ready-2);
 assert.ok(!configuredProviders(env).some(p=>p.id.startsWith("openrouter:")));
 env.AION_OPENROUTER_FREE_VERIFIED="true";
 assert.equal((await inspect()).ready,base.ready-2,"conflicting credentials must not share a single quota");
 sql.exec("UPDATE ai_provider_limits SET evidence_ref=' ' WHERE provider='groq'");
 assert.equal((await inspect()).ready,base.ready-3);
 env.AION_PAUSED="true";
 assert.equal((await inspect()).ready,0);
 assert.equal((await scheduledCycle(env,Date.now())).status,"paused");
});
test("pool can operate independently of manager quorum",async()=>{
 const {env,enable,DB}=await fixture();enable();
 env.GROQ_API_KEY="secret-test";env.AION_GROQ_FREE_VERIFIED="true";
 const rows=await inventory(DB);
 assert.equal(readiness(env,rows).ready,1);
 assert.deepEqual(rows.find(p=>p.ready).routes,["Pool","Studio testo"]);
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

import {routeAgentReview} from "../src/agent-review-router.mjs";
import {publicReason} from "../src/public-reasoner.mjs";
import {buildBrief} from "../src/adviser.mjs";
import {ensureInternalTasks,enqueueEvidenceAudit,drainInternalTasks,internalTaskSnapshot,verifyAudit,auditEvidence} from "../src/internal-tasks.mjs";
import {persistCandidates} from "../src/opportunity-store.mjs";
const reviewBrief=buildBrief("Crypto Work",{candidates:[{source:"githubissues",title:"Public bounty",evidenceExcerpt:"Reward is stated in the public listing",amountMention:true,explicitPermission:false}]});
const reply=JSON.stringify({ref:"C1",quote:"Reward is stated in the public listing",step:"verify_permission"});
test("all direct adapters can serve the agents through the same quota gate; Horde remains an auxiliary route",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();
 Object.assign(env,{AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_HORDE_ENABLED:"true",
  AI:{run:async()=>({response:reply,usage:{total_tokens:13}})},AION_EDGE_MODEL:"@cf/test",AION_EDGE_ZERO_SPEND:"confirmed"});
 for(const {provider:n} of await inventory(DB)){
  if(n==="cloudflare"||n==="ai_horde")continue;
  const k="AION_"+n.toUpperCase();
  env[k+"_KEY"]=n==="openrouter"?env.OPENROUTER_API_KEY:"mock-secret";env[k+"_HOST"]={fetch:async()=>Response.json({usage:{total_tokens:13},choices:[{message:{content:reply}}]})};
  if(n==="blockrun")delete env[k+"_KEY"];
  env[k+"_MODEL"]=n==="blockrun"?"nvidia/nemotron-3.5-lightning":n==="openrouter"?"openrouter/free":n==="kilo"?"mock:free":n==="requesty"?"google/gemma-4-31b-it":"mock";
  env[k+"_ZERO_SPEND"]=env[k+"_COMPATIBILITY"]="confirmed";
 }
 sql.exec("UPDATE ai_infrastructure SET enabled=0");
 const names=(await inventory(DB)).filter(p=>p.infrastructure_type!=="service").map(p=>p.provider);
 let requested=0;
 const fetcher=async(url,options)=>{
  requested++;assert.ok(!options.body.includes("mock-secret"));return Response.json({usage:{total_tokens:13},choices:[{message:{content:reply}}]});
 };
 for(const name of names.filter(n=>n!=="ai_horde")){
  sql.prepare("UPDATE ai_infrastructure SET enabled=1 WHERE provider=?").run(name);
  if(isScout(name))sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(name,new Date().toISOString().slice(0,10),new Date().toISOString(),scoutProviders[name].model);
  if(requested)sql.exec("DELETE FROM ai_review_cache");
  const r=await routeAgentReview(env,"Crypto Work",reviewBrief,{fetcher});
  if(productionBlock(name)){assert.equal(r.status,"local_fallback");assert.equal(await reserveProvider(env,name),false)}else{assert.equal(r.provider,name);assert.equal(r.status,"advice")}
  sql.prepare("UPDATE ai_infrastructure SET enabled=0 WHERE provider=?").run(name);
 }
 sql.exec("UPDATE ai_infrastructure SET enabled=1 WHERE provider='ai_horde'");
 const h=await publicReason(env,"Crypto Work",[],async(url,opts)=>opts.method==="POST"?Response.json({choices:[{message:{content:"Verify source"}}],usage:{total_tokens:13}}):Response.json({data:[{id:"mock"}]}));
 assert.equal(h.status,"advice");
 assert.ok(requested>0);
 const snapshot=await inventory(DB);
 assert.equal(snapshot.filter(p=>p.used===1&&p.ok===1&&p.tokens===13).length,29);
});
test("429 backs off, falls through and does not retry the same engine",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();
 sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider NOT IN ('groq','gemini')");
 sql.exec("UPDATE ai_infrastructure SET priority=1 WHERE provider='groq'; UPDATE ai_provider_limits SET daily_limit=20 WHERE provider='groq'");
 Object.assign(env,{GROQ_API_KEY:"fake",GEMINI_API_KEY:"fake",AION_GROQ_FREE_VERIFIED:"true",AION_GEMINI_FREE_VERIFIED:"true"});
 let groq=0,gemini=0;
 const fetcher=async url=>{
  if(url.includes("groq.com")){groq++;return new Response("",{status:429});}
  gemini++;return Response.json({choices:[{message:{content:reply}}]});
 };
 const r=await routeAgentReview(env,"Crypto Work",reviewBrief,{fetcher});
 assert.equal(r.provider,"gemini");assert.equal(r.attempts.length,2);
 const again=await routeAgentReview(env,"Crypto Work",reviewBrief,{fetcher});
 assert.equal(again.status,"advice");assert.equal(again.provider,"gemini");assert.equal(again.reused,true);assert.equal(gemini,1);
 const changed={...reviewBrief,messages:reviewBrief.messages.map(m=>({...m,content:m.content+" "}))};
 const second=await routeAgentReview(env,"Crypto Work",changed,{fetcher});
 assert.equal(second.provider,"gemini");assert.equal(groq,1);assert.equal(gemini,2);
 const rows=await inventory(DB);
 assert.equal(rows.find(p=>p.provider==="groq").eligible,false);
 assert.equal(await reserveProvider(env,"groq"),false);
 assert.equal(await reserveProvider({...env,AION_PAUSED:"true"},"gemini"),false);
});
test("direct review does not use a provider without recorded permission and skips empty inputs",async()=>{
 const {env,enable,DB}=await fixture();enable();
 let requests=0;
 const fetcher=async()=>{requests++;throw Error("unexpected");};
 const r=await routeAgentReview(env,"Crypto Work",reviewBrief,{fetcher});
 assert.equal(r.status,"local_fallback");
 env.AION_OPENROUTER_FREE_VERIFIED="true";
 assert.equal((await routeAgentReview(env,"Crypto Work",{items:[]},{fetcher})).status,"no_candidates");
 assert.equal(requests,0);
 assert.ok((await inventory(DB)).every(p=>p.used===0));
});
const evidence={candidates:[{source:"githubissues",id:"real-1",title:"Public test bounty",url:"https://github.com/example/repo/issues/1",amountMention:true,explicitPermission:false},
 {source:"Silicon Wage",id:"task-2",title:"Registry identification",url:"https://siliconwage.com/v2/jobs/ABC.html",amountMention:false,explicitPermission:false}]};
test("internal queue deduplicates candidate audits, validates results and reports actual completion",async()=>{
 const {env,DB}=await fixture();await ensureInternalTasks(DB);
 assert.equal(await enqueueEvidenceAudit(DB,"Crypto Work",evidence),true);
 assert.equal(await enqueueEvidenceAudit(DB,"Crypto Work",{candidates:[...evidence.candidates].reverse()}),false);
 assert.equal(await enqueueEvidenceAudit(DB,"Crypto Work",{candidates:[]}),false);
 const r=await drainInternalTasks(env);
 assert.equal(r.verified,1);
 const result=await internalTaskSnapshot(DB);
 assert.equal(result.states[0].status,"verified");
 assert.equal(result.recent[0].report.count,2);
 assert.equal(result.recent[0].report.credited,false);
 assert.equal((await drainInternalTasks(env)).processed,0);
});
test("expired claims are recovered and unverified results never become completed",async()=>{
 const {env,DB,sql}=await fixture();await ensureInternalTasks(DB);
 let t=Date.now();const now=()=>t;
 await enqueueEvidenceAudit(DB,"Test & Earn",evidence,t);
 sql.exec("UPDATE internal_tasks SET status='running',attempts=1,available_at=0");
 const bad=items=>{const output=auditEvidence(items);output.rows[0].next="pay";return output;};
 assert.equal((await drainInternalTasks(env,{now,executor:bad})).failed,1);
 assert.equal((await internalTaskSnapshot(DB)).states[0].status,"queued");
 assert.equal((await drainInternalTasks(env,{now})).processed,0);
 t+=180000;
 assert.equal((await drainInternalTasks(env,{now})).verified,1);
 assert.equal((await internalTaskSnapshot(DB)).recent[0].attempts,3);
 const rows=[{source:"a",id:"b",title:"c",url:"https://example.test",amount:false,permission:false}];
 assert.equal(verifyAudit(rows,{...auditEvidence(rows),credited:true}),false);
 assert.equal(verifyAudit(rows,{...auditEvidence(rows),rows:[]}),false);
});
test("concurrent queue drains claim each audit only once and honor pause",async()=>{
 const {env,DB}=await fixture();await ensureInternalTasks(DB);
 const time=Date.now();let now=()=>time;
 for(let i=0;i<15;i++)await enqueueEvidenceAudit(DB,"Agent "+i,evidence,time);
 assert.equal((await drainInternalTasks({...env,AION_PAUSED:"true"},{now})).processed,0);
 const runs=await Promise.all(Array.from({length:10},()=>drainInternalTasks(env,{now})));
 assert.equal(runs.reduce((n,r)=>n+r.verified,0),15);
 const result=await internalTaskSnapshot(DB);
 assert.deepEqual(result.states.map(r=>[r.status,r.count,r.attempts]),[["verified",15,15]]);
});
test("batch inserts forty opportunities without duplicate telemetry or eligibility",async()=>{
 const {DB,sql}=await fixture();
 sql.exec(`CREATE TABLE opportunities(id TEXT PRIMARY KEY,agent TEXT,source_url TEXT,title TEXT,status TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
 CREATE TABLE task_telemetry(task_id TEXT PRIMARY KEY,platform TEXT,stage TEXT,discovered_at TEXT,last_update_at TEXT)`);
 const sources=["Silicon Wage","AgentPay"].map(name=>({name,url:"https://example.test",data:Array.from({length:20},(_,i)=>({id:i,title:"Task "+i}))}));
 assert.equal((await persistCandidates(DB,"Crypto Work",sources)).inserted,40);
 assert.equal((await persistCandidates(DB,"Test & Earn",sources)).inserted,0);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM task_telemetry WHERE stage='discovered'").get().n,40);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM opportunities WHERE status='eligible'").get().n,0);
});
test("Worker scheduled cycle produces independently verified internal work from a retrieved candidate",async(t)=>{
 const {env,sql}=await fixture();
 sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 sql.exec(`CREATE TABLE task_telemetry(task_id TEXT PRIMARY KEY,platform TEXT,stage TEXT,discovered_at TEXT,last_update_at TEXT,currency TEXT,currency_decimals INTEGER,reward_minor INTEGER,cost_minor INTEGER);
 CREATE TABLE aionc_ledger(id TEXT PRIMARY KEY,account TEXT,units INTEGER,reason TEXT,created_at TEXT DEFAULT CURRENT_TIMESTAMP)`);
 const github={id:1234,title:"Public software testing bounty",body:"A documented reward of 5 USD. Automation allowed for factual checks.",html_url:"https://github.com/example/repo/issues/1",state:"open",labels:[]};
 await ensureInternalTasks(env.DB); // In production the hourly learning run creates it.
 await saveFocus(env.DB,"all");
 const requests=[];
 t.mock.method(globalThis,"fetch",async(url,options={})=>{
  requests.push(String(url));assert.notEqual(options.method,"POST");
  if(String(url).includes("/search/issues"))return Response.json({items:[github]});
  if(String(url).includes("openrouter.ai/api/v1/key"))return Response.json({data:{free_model_daily_requests:{used:1,limit:50,remaining:49}}});
  return Response.json({items:[],data:[]});
 });
 const slot=Math.floor(Date.now()/300000);const when=(slot-(slot%5-4+5)%5)*300000;
 await worker.scheduled({cron:"*/5 * * * *",scheduledTime:when},env);
 // The checks that a session leaves behind run in the minute after it.
 await worker.scheduled({cron:"* * * * *",scheduledTime:Math.ceil(Date.now()/3600000)*3600000+60000},env);
 assert.ok(requests.some(u=>u.includes("/search/issues")));
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM internal_tasks WHERE status='verified'").get().n,1);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM payments").get().n,0);
 const req=new Request("https://example.test/api/status?view=dashboard",{headers:{Authorization:"Bearer "+env.AION_VIEW_TOKEN}});
 const res=await worker.fetch(req,env,{waitUntil(){}});
 assert.equal(res.status,200);
 const snapshot=await res.json();
 assert.equal(snapshot.internalTasks.states[0].status,"verified");
 assert.equal(snapshot.internalTasks.recent[0].report.rows[0].next,"check_scope");
});
import {recoverInterruptedRuns} from "../src/run-recovery.mjs";
test("stale research records are closed without crediting revenue or interrupting fresh work",async()=>{
 const {env,sql,DB}=await fixture();
 sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 const time=Date.now(),add=sql.prepare("INSERT INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,'Crypto Work',?,'running','original')");
 add.run("cron-old",new Date(time-3600000).toISOString());
 add.run("cron-new",new Date(time-60000).toISOString());
 add.run("other",new Date(time-3600000).toISOString());
 assert.equal(await recoverInterruptedRuns(DB,time),1);
 const records=sql.prepare("SELECT id,status,finished_at,summary FROM agent_runs ORDER BY id").all();
 assert.equal(records.find(r=>r.id==="cron-old").status,"interrupted");
 assert.equal(records.find(r=>r.id==="cron-old").summary,"original");
 assert.equal(records.filter(r=>r.status==="running").length,2);
 const req=new Request("https://example.test/api/health");
 let health=await (await worker.fetch(req,env,{waitUntil(){}})).json();
 assert.equal(health.release,"task-routing-v4");assert.equal(health.taskQueue,"initialization_pending");
 await ensureInternalTasks(DB);
 health=await (await worker.fetch(req,env,{waitUntil(){}})).json();
 assert.equal(health.taskQueue,"schema_ready");
});
import {runProviderDiagnostic,verifyDiagnostic} from "../src/provider-diagnostics.mjs";
test("initial provider diagnostic sends one reviewed free-only request and verifies actual answer",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 env.AION_OPENROUTER_FREE_VERIFIED="true";
 let calls=0;
 const fetcher=async(url,options)=>{
  calls++;assert.match(url,/openrouter\.ai/);
  const body=JSON.parse(options.body);
  assert.equal(body.model,"openrouter/free");
  assert.deepEqual(body.provider.max_price,{prompt:0,completion:0});
  assert.match(body.messages[1].content,/19 \+ 23/);
  return Response.json({usage:{total_tokens:24},choices:[{message:{content:'{"answer":42}'}}]});
 };
 const concurrent=await Promise.all(Array.from({length:8},()=>runProviderDiagnostic(env,{fetcher})));
 assert.equal(concurrent.filter(x=>x.status==="verified").length,1);
 assert.equal(calls,1);
 assert.equal(sql.prepare("SELECT answer FROM ai_provider_diagnostics WHERE provider='openrouter'").get().answer,42);
 assert.equal((await inventory(DB)).find(x=>x.provider==="openrouter").ok,1);
 assert.equal((await runProviderDiagnostic(env,{fetcher})).status,"no_due_diagnostic");
 assert.equal(calls,1);
});
test("diagnostic rejects wrong answer and remains within quota even after invalid response",async()=>{
 const {env,enable,DB,sql}=await fixture();enable();sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");env.AION_OPENROUTER_FREE_VERIFIED="true";
 let calls=0;
 const fetcher=async()=>{calls++;return Response.json({choices:[{message:{content:'{"answer":41}'}}]});};
 assert.equal((await runProviderDiagnostic(env,{fetcher})).status,"failed");
 assert.equal((await runProviderDiagnostic(env,{fetcher})).status,"no_due_diagnostic");
 assert.equal(calls,1);
 assert.equal((await inventory(DB)).find(p=>p.provider==="openrouter").failed,1);
 assert.equal(verifyDiagnostic('{"answer":"42"}'),false);
 assert.equal(verifyDiagnostic('{"answer":42,"claim":"payment"}'),false);
});
test("diagnostic makes no call while paused or before explicit D1 activation",async()=>{
 const {env,DB}=await fixture();env.AION_OPENROUTER_FREE_VERIFIED="true";
 let calls=0;const fetcher=async()=>{calls++;throw Error("unexpected");};
 assert.equal((await runProviderDiagnostic(env,{fetcher})).status,"no_due_diagnostic");
 assert.equal((await runProviderDiagnostic({...env,AION_PAUSED:"true"},{fetcher})).status,"disabled");
 assert.equal(calls,0);
 assert.ok((await inventory(DB)).every(p=>p.used===0));
});
import {account,REST_AFTER} from "../manager/accounting.mjs";
test("the exact fault is stored without a provider's own words, and a saved key is told apart from permission",async()=>{
 const {env,DB,enable}=await fixture();enable();
 const row=async n=>(await inventory(DB)).find(p=>p.provider===n);
 for(const [message,stored] of [["Provider unavailable: 503","http_503"],["empty_response","empty_response"],["Bad key sk-secret at https://x","provider_error"]]){
  await assert.rejects(account(env,"groq",async()=>{throw Error(message)}));assert.equal((await row("groq")).last_error,stored);
 }
 await account(env,"groq",async()=>"ok");assert.equal((await row("groq")).last_error,null);
 Object.assign(env,{GEMINI_API_KEY:"secret-test",AION_CLOUDFLARE_PLAN:"paid"});
 const rows=await inventory(DB);readiness(env,rows);const of=n=>rows.find(p=>p.provider===n);
 assert.equal(of("gemini").keyPresent,true);assert.equal(of("gemini").ready,false);
 assert.equal(of("mistral").keyPresent,false);assert.equal(of("kilo").keyPresent,null);
 assert.equal(of("cloudflare").costGuard,true);assert.match(of("cloudflare").reason,/protezione costi/);
 assert.ok(!JSON.stringify(rows).includes("secret-test"));
});
test("three consecutive failures pause only that engine for five minutes, and one good answer clears the count",async()=>{
 const {env,DB,sql,enable}=await fixture();enable();
 const fail=()=>assert.rejects(account(env,"kilo",async()=>{throw Error("empty_response")}));
 const rest=async()=>{const p=(await inventory(DB)).find(x=>x.provider==="kilo");return [p.eligible,p.cooldown_reason,Math.round((p.cooldown_until-Date.now())/60000)];};
 for(let i=1;i<REST_AFTER;i++)await fail();
 assert.equal((await rest())[0],true);
 await fail();assert.deepEqual(await rest(),[false,"repeated_failures",5]);
 assert.equal(await reserveProvider(env,"kilo"),false);
 assert.equal(await reserveProvider(env,"groq"),true,"other providers are not paused");
 await fail();assert.equal((await rest())[2],5);
 for(let i=0;i<9;i++)await fail();
 assert.equal((await rest())[2],5);
 for(let i=0;i<6;i++)await assert.rejects(account(env,"groq",async()=>{throw Error("Provider unavailable: 429")}));
 assert.equal((await inventory(DB)).find(x=>x.provider==="groq").cooldown_reason,"rate_limit");
 await account(env,"kilo",async()=>"ok");
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM ai_engine_streaks WHERE provider='kilo'").get().n,0);
 sql.exec("UPDATE ai_provider_backoff SET cooldown_until=0");
 await fail();assert.equal((await rest())[0],true);
});
test("the engine that answers real calls goes before one that mostly fails today",async()=>{
 const {env,enable,sql}=await fixture();enable();
 sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider NOT IN ('groq','gemini');UPDATE ai_infrastructure SET successful_calls=5,priority=1");
 Object.assign(env,{GROQ_API_KEY:"fake",GEMINI_API_KEY:"fake",AION_GROQ_FREE_VERIFIED:"true",AION_GEMINI_FREE_VERIFIED:"true"});
 for(const [bad,good] of [["groq","gemini"],["gemini","groq"]]){
  sql.exec(`DELETE FROM ai_daily_usage;INSERT INTO ai_daily_usage VALUES('${bad}',date('now'),2,20,NULL,NULL,0),('${good}',date('now'),20,2,NULL,NULL,0)`);
  const r=await routeAgentReview(env,"Crypto Work",reviewBrief,{remember:false,fetcher:async()=>Response.json({choices:[{message:{content:reply}}]})});
  assert.equal(r.provider,good);
 }
});


test("oversized requests remain accounted but never suspend an engine or lift a rate limit",async()=>{
 const {env,DB,sql,enable}=await fixture();enable();
 for(let i=0;i<8;i++)await assert.rejects(account(env,"kilo",async()=>{throw Error("input_too_large")}));
 const row=(await inventory(DB)).find(x=>x.provider==="kilo");
 assert.equal(row.failed,8);
 assert.equal(row.last_error,"input_too_large");
 assert.equal(row.eligible,true);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM ai_engine_streaks WHERE provider='kilo'").get().n,0);
 await assert.rejects(account(env,"kilo",async()=>{throw Error("Provider unavailable: 429")}));
 const before=sql.prepare("SELECT * FROM ai_provider_backoff WHERE provider='kilo'").get();
 await assert.rejects(account(env,"kilo",async()=>{throw Error("input_too_large")}));
 assert.deepEqual(sql.prepare("SELECT * FROM ai_provider_backoff WHERE provider='kilo'").get(),before);
});

test("all scout adapters reject oversized input before reserving quota",async()=>{
 const {env,DB,enable}=await fixture();enable();
 let calls=0;
 for(const name of Object.keys(scoutProviders)){
  const run=wrapProvider(env,{id:name+":mock",complete:async()=>{calls++;return "unexpected"}});
  await assert.rejects(run.complete({role:"review",input:"è".repeat(13000)}),/input_too_large/);
 }
 assert.equal(calls,0);
 assert.ok((await inventory(DB)).every(p=>p.used===0));
});

test("legacy internal cooldown reconciliation shortens legacy pauses and preserves longer limits",async()=>{
 const {DB,sql}=await fixture();
 const now=Date.now();
 for(const [name,reason,delay] of [["kilo","repeated_failures",1200000],["groq","rate_limit",14400000]]){
  sql.prepare("INSERT INTO ai_engine_streaks VALUES(?,?,?)").run(name,8,now);
  sql.prepare("INSERT INTO ai_provider_backoff VALUES(?,?,?)").run(name,now+delay,reason);
 }
 const {ensureAccounting}=await import("../manager/accounting.mjs");
 await ensureAccounting(DB);await ensureAccounting(DB);
 const get=name=>sql.prepare("SELECT cooldown_until FROM ai_provider_backoff WHERE provider=?").get(name).cooldown_until;
 assert.equal(get("kilo"),now+300000);
 assert.equal(get("groq"),now+14400000);
});
