import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {cloudProvider} from "../manager/cloud-providers.mjs";
import {configuredProviders,agentReviewProviders} from "../manager/routes.mjs";
import {managerDue,scheduledCycle} from "../manager/scheduled-runtime.mjs";
const {vars}=JSON.parse(readFileSync(new URL("../wrangler.jsonc",import.meta.url),"utf8"));
test("Groq limits reasoning and uses its own token parameter",async()=>{
 let body;
 const p=cloudProvider({vendor:"groq",model:"openai/gpt-oss-20b",key:"fake",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
  fetchImpl:async(url,o)=>{body=JSON.parse(o.body);return Response.json({choices:[{message:{content:"ok"}}]})}});
 assert.equal(await p.complete({role:"test",input:"x",maxTokens:1500}),"ok");
 assert.equal(body.reasoning_effort,"low");assert.equal(body.include_reasoning,false);
 assert.equal(body.max_completion_tokens,1500);assert.equal("max_tokens" in body,false);
});
test("deployed configuration lists every engine whose single secret exists",()=>{
 const env={...vars,AI:{run(){}}},ids=e=>configuredProviders(e).map(p=>p.id.split(":")[0]);
 assert.deepEqual(ids(env),["cloudflare","ovhcloud","kilo"]);
 assert.deepEqual(ids({...env,GROQ_API_KEY:"fake"}),["cloudflare","groq","ovhcloud","kilo"]);
 const all={...env,GROQ_API_KEY:"fake",OPENROUTER_API_KEY:"fake",AION_OPENROUTER_MODEL:"openrouter/free",ZAI_API_KEY:"fake",REQUESTY_API_KEY:"fake",SEALION_API_KEY:"fake"};
 assert.deepEqual(ids(all),["cloudflare","groq","openrouter","zai","ovhcloud","requesty","sealion","kilo"]);
 assert.ok(agentReviewProviders({...env,GROQ_API_KEY:"fake"},"Crypto Work").some(p=>p.id==="groq:openai/gpt-oss-120b"));
});
test("manager cycles are spaced and still reach every agent group",async()=>{
 const due=Array.from({length:24*5*5},(_,i)=>i).filter(i=>managerDue(i,"120"));
 assert.equal(due.length,25);
 assert.deepEqual([...new Set(due.map(i=>i%5))].sort(),[0,1,2,3,4]);
 for(const bad of [undefined,"abc","0","-5"])assert.equal([...Array(288).keys()].filter(i=>managerDue(i,bad)).length,12);
 const now=Date.now(),slot=Math.floor(now/300000);
 const r=await scheduledCycle({DB:{},AION_SCHEDULER_ENABLED:"yes",AION_TEAM_EVAL:"off"},now);
 assert.equal(r.status,managerDue(slot)?"insufficient_providers":"not_due");
});
import {DatabaseSync} from "node:sqlite";
import {readdirSync} from "node:fs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
test("a real scheduled cycle uses only engines that already answered and stores who did what",async t=>{
 const sql=new DatabaseSync(":memory:"),dir=new URL("../migrations/",import.meta.url);
 for(const f of readdirSync(dir).sort())sql.exec(readFileSync(new URL(f,dir),"utf8"));
 const DB={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>({meta:s.run(...p)}),first:()=>s.get(...p),all:()=>({results:s.all(...p)})}},batch:l=>l.map(x=>x.run())};
 await ensureInfrastructure(DB);await syncIntegrationKnowledge(DB);
 sql.exec(`UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,successful_calls=(provider IN ('cloudflare','groq','zai')) WHERE provider IN ('cloudflare','groq','zai','ovhcloud','kilo');
 INSERT INTO ai_provider_limits SELECT provider,50,5,1,'test','test' FROM ai_infrastructure;
 INSERT INTO opportunities(id,agent,source_url,title,status) VALUES('o','Test & Earn','https://example.org','Task','eligible');
 INSERT INTO opportunity_reviews(opportunity_id,verdict,reasons,rules_version,checked_at,next_check_at) VALUES('o','eligible','[]',1,0,0)`);
 const hosts=[];
 t.mock.method(globalThis,"fetch",async url=>{hosts.push(new URL(url).host);return Response.json({choices:[{message:{content:"ok"}}]})});
 const env={...vars,DB,GROQ_API_KEY:"fake",ZAI_API_KEY:"fake",AION_MANAGER_INTERVAL_MINUTES:"5",AI:{run:async()=>({response:"ok"})}};
 const r=await scheduledCycle(env,Date.now());
 assert.equal(r.status,"reviewed_proposal");assert.equal(r.engines,3);
 assert.deepEqual([...new Set(hosts)].sort(),["api.groq.com","api.z.ai"]);
 assert.equal(sql.prepare("SELECT status FROM ai_team_runs").get().status,"reviewed_proposal");
});
