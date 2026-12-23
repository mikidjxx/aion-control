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
 const all={...env,GROQ_API_KEY:"fake",OPENROUTER_API_KEY:"fake",AION_OPENROUTER_MODEL:"openrouter/free",ZAI_API_KEY:"fake",REQUESTY_API_KEY:"fake"};
 assert.deepEqual(ids(all),["cloudflare","groq","openrouter","zai","ovhcloud","requesty","kilo"]);
 assert.ok(agentReviewProviders({...env,GROQ_API_KEY:"fake"},"Crypto Work").some(p=>p.id==="groq:openai/gpt-oss-120b"));
});
test("manager cycles are spaced and still reach every agent group",async()=>{
 const due=Array.from({length:24*5*5},(_,i)=>i).filter(i=>managerDue(i,"120"));
 assert.equal(due.length,25);
 assert.deepEqual([...new Set(due.map(i=>i%5))].sort(),[0,1,2,3,4]);
 for(const bad of [undefined,"abc","0","-5"])assert.equal([...Array(288).keys()].filter(i=>managerDue(i,bad)).length,12);
 const now=Date.now(),slot=Math.floor(now/300000);
 const r=await scheduledCycle({DB:{},AION_SCHEDULER_ENABLED:"yes"},now);
 assert.equal(r.status,managerDue(slot)?"insufficient_providers":"not_due");
});
