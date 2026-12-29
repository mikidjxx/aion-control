import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure,activateAttestedScouts} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {configuredProviders} from "../manager/routes.mjs";
import {scoutKey,scoutCatalog} from "../manager/scout-providers.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {runProviderDiagnostic} from "../src/provider-diagnostics.mjs";

const base={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes"};
const envForGroq={...base,AION_GROQ_KEY:"mock-key",AION_GROQ_ZERO_SPEND:"confirmed",AION_GROQ_MODEL:"openai/gpt-oss-120b"};
async function setup(){
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 return db;
}
test("a configured existing cloud engine is enrolled and must pass diagnosis before production",async()=>{
 const db=await setup(),env={...envForGroq,DB:db};
 const now=Date.now();
 assert.equal(await activateAttestedScouts(env,configuredProviders(env)),1);
 assert.equal(await activateAttestedScouts(env,configuredProviders(env)),0);
 assert.equal(await reserveProvider(env,"groq",now),false);
 const r=await runProviderDiagnostic(env,{now:()=>now,fetcher:async(url,init)=>{
  assert.equal(url,"https://api.groq.com/openai/v1/chat/completions");
  assert.equal(JSON.parse(init.body).model,"openai/gpt-oss-120b");
  return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}});
 }});
 assert.equal(r.provider,"groq");assert.equal(r.status,"verified");
 assert.equal(db.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='groq'").get().status,"diagnostic_verified");
 assert.equal(await reserveProvider(env,"groq",now+60000,{tokenReserve:1000}),true);
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0,zero_cost_verified=0 WHERE provider='groq'");
 assert.equal(await activateAttestedScouts(env,configuredProviders(env)),0);
});
test("failed, blocked and historically suspended rows are not enrolled",async()=>{
 const db=await setup(),env={...envForGroq,DB:db,AION_OVHCLOUD_ZERO_SPEND:"confirmed",AION_OVHCLOUD_MODEL:"Mistral-Small",AION_BLOCKRUN_ZERO_SPEND:"confirmed",AION_BLOCKRUN_MODEL:"nvidia/nemotron-3.5-lightning"};
 db.sql.exec("UPDATE ai_infrastructure SET status='billing_blocked' WHERE provider='groq'");
 assert.equal(await activateAttestedScouts(env,configuredProviders(env)),0);
 assert.equal(await reserveProvider(env,"groq"),false);
});
test("an explicit zero-spend denial overrides packed credentials",()=>{
 const env={...base,AION_SCOUT_KEYS:JSON.stringify({inferall:{key:"fake",freeOnly:true}}),AION_INFERALL_ZERO_SPEND:"no"};
 assert.equal(scoutKey(env,"inferall"),null);
 assert.equal(scoutCatalog(env).providers.find(p=>p.provider==="inferall").freeConfirmed,false);
 assert.equal(configuredProviders(env).length,0);
});
test("a confirmed OpenRouter account has a default zero-price model but unconfirmed ones stay off",()=>{
 const env={...base,AION_OPENROUTER_KEY:"fake",AION_OPENROUTER_ZERO_SPEND:"confirmed"};
 assert.ok(configuredProviders(env).some(p=>p.id==="openrouter:openrouter/free"));
 assert.equal(configuredProviders({...env,AION_OPENROUTER_ZERO_SPEND:"no"}).length,0);
});
