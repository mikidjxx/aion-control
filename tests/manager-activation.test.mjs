import test from "node:test";
import {expandProviderConfig} from "../src/worker.mjs";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {cloudProvider} from "../manager/cloud-providers.mjs";
import {configuredProviders,agentReviewProviders} from "../manager/routes.mjs";
import {scheduledCycle} from "../manager/scheduled-runtime.mjs";
const vars=expandProviderConfig(JSON.parse(readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8")).vars);
test("Groq limits reasoning and uses its own token parameter",async()=>{
 let body;
 const p=cloudProvider({vendor:"groq",model:"openai/gpt-oss-20b",key:"fake",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
  fetchImpl:async(url,o)=>{body=JSON.parse(o.body);return Response.json({choices:[{message:{content:"ok"}}]})}});
 assert.equal(await p.complete({role:"test",input:"x",maxTokens:1500}),"ok");
 assert.equal(body.reasoning_effort,"low");assert.equal(body.include_reasoning,false);
 assert.equal(body.max_completion_tokens,1500);assert.equal("max_tokens" in body,false);
});
test("BlockRun is called without a key and only for its free models",async()=>{
 const make=(model,key)=>cloudProvider({vendor:"blockrun",model,key,freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,fetchImpl:async(url,o)=>{sent=[url,o.headers.Authorization];return Response.json({choices:[{message:{content:"ok"}}]})}});let sent;
 assert.equal(await make(vars.AION_BLOCKRUN_MODEL).complete({role:"t",input:"x"}),"ok");assert.deepEqual(sent,["https://blockrun.ai/api/v1/chat/completions",undefined]);
 assert.equal(make("openai/gpt-6").enabled,false);assert.equal(make(vars.AION_BLOCKRUN_MODEL,"brk_x").enabled,false);
});
test("deployed configuration lists every engine whose single secret exists",()=>{
 const env={...vars,AI:{run(){}}},ids=e=>configuredProviders(e).map(p=>p.id.split(":")[0]);
 assert.deepEqual(ids(env),["cloudflare","ovhcloud","kilo","blockrun"]);
 assert.deepEqual(ids({...env,GROQ_API_KEY:"fake"}),["cloudflare","groq","ovhcloud","kilo","blockrun"]);
 const all={...env,GROQ_API_KEY:"fake",OPENROUTER_API_KEY:"fake",AION_OPENROUTER_MODEL:"openrouter/free",ZAI_API_KEY:"fake",REQUESTY_API_KEY:"fake",SEALION_API_KEY:"fake"};
 assert.deepEqual(ids(all),["cloudflare","groq","openrouter","zai","ovhcloud","requesty","sealion","kilo","blockrun"]);
 assert.ok(agentReviewProviders({...env,GROQ_API_KEY:"fake"},"Crypto Work").some(p=>p.id==="groq:openai/gpt-oss-120b"));
});
import {DatabaseSync} from "node:sqlite";
import {readdirSync} from "node:fs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
test("a real scheduled cycle prefers proven engines and keeps eligible fallback engines when needed",async t=>{
 // Use a non-evaluation slot; a clock on a three-hour boundary otherwise re-runs the team evaluation.
 const instant=Date.now(),slot=Math.floor(instant/300000),fixed=slot%12===0?instant+300000:instant;
 t.mock.method(Date,"now",()=>fixed);
 const sql=new DatabaseSync(":memory:"),dir=new URL("../migrations/",import.meta.url);
 for(const f of readdirSync(dir).sort())sql.exec(readFileSync(new URL(f,dir),"utf8"));
 const DB={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>({meta:s.run(...p)}),first:()=>s.get(...p),all:()=>({results:s.all(...p)})}},batch:l=>l.map(x=>x.run())};
 await ensureInfrastructure(DB);await syncIntegrationKnowledge(DB);
 sql.exec(`UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,successful_calls=(provider IN ('cloudflare','groq','zai')) WHERE provider IN ('cloudflare','groq','zai','ovhcloud','kilo');
 INSERT INTO ai_provider_limits SELECT provider,50,5,1,'test','test' FROM ai_infrastructure;
 INSERT INTO opportunities(id,agent,source_url,title,status) VALUES('o','Test & Earn','https://example.org','Task','eligible');
 INSERT INTO opportunity_reviews(opportunity_id,verdict,reasons,reward_minor,currency,currency_decimals,rules_version,checked_at,next_check_at) VALUES('o','eligible','[]',9000,'USD',2,1,0,0)`);
 const hosts=[];let accept=true;
 t.mock.method(globalThis,"fetch",async(url,o)=>{hosts.push(new URL(url).host);return Response.json({choices:[{message:{content:/You check/.test(o.body)?JSON.stringify({verdicts:{A:accept},notes:"n"}):"ok"}}]})});
 assert.equal(vars.AION_SCHEDULER_ENABLED,"no");assert.equal(vars.AION_DIRECT_VIDEO_ONLY,"true");
 const env={...vars,AION_SCHEDULER_ENABLED:"yes",AION_WORK_SEARCH:"true",DB,GROQ_API_KEY:"fake",ZAI_API_KEY:"fake",AI:{run:async(m,b)=>({response:/You check/.test(b.messages[0].content)?JSON.stringify({verdicts:{A:accept},notes:"n"}):"ok"})}};
 const minute=n=>{sql.exec("UPDATE provider_quota SET minute_used=0");return scheduledCycle(env,Date.now()+n)};
 const r=await minute(0);
 assert.equal(r.status,"reviewed_proposal");
 assert.deepEqual(r.trace.map(x=>x.role),["solver","critic"]);assert.equal(r.engines,2);
 assert.ok(!hosts.some(h=>/ovh|kilo/.test(h)));
 // The plan exists, so the next run measures the engines instead, and spare capacity is used for persisted autonomous work.
 sql.exec("UPDATE ai_team_runs SET slot=slot-1");
 assert.equal((await minute(0)).status,"evaluated");
 for(let i=0;i<11;i++)sql.exec("INSERT INTO ai_team_evals VALUES("+(i+1)+",'selezione','{}','2026')");
 const before=hosts.length,idle=await minute(0);
 assert.equal(idle.kind,"idle_work");
 const saved=sql.prepare("SELECT status,result FROM ai_idle_work ORDER BY slot DESC LIMIT 1").get();
 assert.equal(saved.status,"reviewed_proposal");assert.equal(saved.result,"ok");
 assert.ok(hosts.length>=before);
 // Completion-first pauses unrelated exercises/proposals while the promoted project is open.
 assert.equal((await minute(0)).status,"studio_project_in_progress");
 sql.exec("UPDATE studio_stories SET stage='stopped'");
 // A rejected plan brings in one more engine and a combination.
 accept=false;
 sql.exec("DELETE FROM ai_team_runs");
 const wide=await minute(0);
 // An engine that has used its one call of the minute hands the combination to the next one, without a request.
 assert.deepEqual(wide.trace.filter(x=>x.status==="ok").map(x=>x.role),["solver","critic","solver","combiner"]);
 assert.ok(wide.trace.every(x=>x.status==="ok"||x.error==="Provider quota unavailable"));
 // The wider pass may use a fourth, already enabled free engine rather than stop on a depleted one.
 assert.ok(wide.engines===3||wide.engines===4);
 assert.equal(wide.engines,new Set(wide.trace.filter(x=>x.status==="ok").map(x=>x.provider)).size);
 assert.equal(wide.trace.filter(x=>x.status==="ok").length,4);
 sql.close();
});


test("OVHcloud and BlockRun enter the diagnostic queue, without overriding an operator suspension",async()=>{
 const {database}=await import("./helpers/d1.mjs"),{ensureInfrastructure,activateAttestedScouts}=await import("../manager/infrastructure-registry.mjs");
 assert.equal(vars.AION_PUBLIC_MODEL_RETEST,"false");
 const DB=database(),env={...vars,AION_PUBLIC_MODEL_RETEST:"true",DB};await ensureInfrastructure(DB);
 await activateAttestedScouts(env,configuredProviders(env));
 for(const name of ["ovhcloud","blockrun"])assert.equal(DB.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider=?").get(name).status,"diagnostic_pending");
 DB.sql.exec("UPDATE ai_infrastructure SET enabled=0,status='suspended' WHERE provider='blockrun'");
 await activateAttestedScouts(env,configuredProviders(env));
 assert.equal(DB.sql.prepare("SELECT enabled FROM ai_infrastructure WHERE provider='blockrun'").get().enabled,0);
});
