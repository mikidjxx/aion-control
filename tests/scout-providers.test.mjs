import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure,ensureScoutRegistry,activateAttestedScouts} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {researchNames} from "../manager/research-services.mjs";
import {configuredScoutProviders,scoutProviders,scoutKey,scoutCatalog} from "../manager/scout-providers.mjs";
import {configuredProviders,agentReviewProviders} from "../manager/routes.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {account} from "../manager/accounting.mjs";
import {publicUUID,AISENSE_URL} from "../manager/aisense-tools.mjs";
import {runProviderDiagnostic} from "../src/provider-diagnostics.mjs";
const now=Date.UTC(2026,11,29,12);
const base={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes"};
const envFor=name=>({...base,AION_SCOUT_KEYS:JSON.stringify({[name]:{key:"fake-test-token",freeOnly:true}})});
async function setup(name){
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 if(name)db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(name);
 return db;
}
test("new models are off until operator attests free-only; arbitrary hosts or models cannot be configured",async()=>{
 assert.equal(configuredScoutProviders({...base,AION_FREEAGENT_KEY:"fake-token"}).length,0);
 assert.equal(configuredScoutProviders({...envFor("freeagent"),AION_D1_ROUTING:"no"}).length,0);
 assert.equal(scoutKey({...base,AION_SCOUT_KEYS:'{"freeagent":{"key":"fake","freeOnly":false}}'},"freeagent"),null);
 for(const name of Object.keys(scoutProviders)){
  let calls=0;
  const env={...envFor(name),["AION_"+name.toUpperCase()+"_MODEL"]:"paid-model"};
  const fetcher=async(url,init)=>{calls++;assert.equal(url,scoutProviders[name].url);const b=JSON.parse(init.body);assert.equal(b.model,scoutProviders[name].model);assert.equal(b.max_tokens,1800);assert.equal(init.redirect,"error");assert.equal(b.stream,false);return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})};
  const [p]=configuredScoutProviders(env,fetcher);
  assert.equal(await p.complete({role:"test",input:"sum",maxTokens:90000}), '{"answer":42}');
  await assert.rejects(p.complete({role:"test",input:"a".repeat(13000)}),/input_too_large/);
  assert.equal(calls,1);
  assert.ok(configuredProviders(env).some(p=>p.id.startsWith(name+":")));
  assert.ok(agentReviewProviders(env,"Crypto Work").some(p=>p.id.startsWith(name+":")));
 }
});
test("registry and atomic reservation gate production on diagnostic and conservative quota",async()=>{
 const db=await setup("gonka"),env={DB:db,...envFor("gonka")};
 assert.equal(db.sql.prepare("SELECT enabled FROM ai_infrastructure WHERE provider='freeagent'").get().enabled,0);
 assert.equal(await reserveProvider(env,"gonka",now),false);
 assert.equal(await reserveProvider(env,"gonka",now,{diagnostic:true}),true);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run("gonka",new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders.gonka.model);
 assert.equal(await reserveProvider(env,"gonka",now),false);
 assert.equal(await reserveProvider(env,"gonka",now+60000),true);
 assert.equal(await reserveProvider(env,"gonka",now+120000),false);
});
test("billing error disables a scout engine immediately and logs no key",async()=>{
 const db=await setup("talos"),env={DB:db,...envFor("talos")};
 await assert.rejects(account(env,"talos",()=>{throw Error("Provider unavailable: 402")}),/402/);
 const row=db.sql.prepare("SELECT enabled,zero_cost_verified,status FROM ai_infrastructure WHERE provider='talos'").get();
 assert.equal(row.enabled,0);assert.equal(row.zero_cost_verified,0);assert.equal(row.status,"billing_blocked");
 assert.equal(await reserveProvider(env,"talos",now,{diagnostic:true}),false);
});
test("AI SENSE uses only public read-only UUID; rejects malformed output",async()=>{
 const uuid="11ce9c91-0065-49a2-9864-ab5722a05969";
 const fetcher=async(url,init)=>{assert.equal(url,AISENSE_URL);assert.equal(init.method,"GET");assert.equal(init.headers.Authorization,undefined);return Response.json({uuid})};
 assert.equal(await publicUUID({fetcher}),uuid);
 await assert.rejects(publicUUID({fetcher:async()=>Response.json({uuid:"bad"})}),/invalid_response/);
 const db=await setup();const result=await runProviderDiagnostic({...base,DB:db},{fetcher});
 assert.equal(result.provider,"aisense");assert.equal(result.status,"verified");
 assert.equal(await reserveProvider({...base,DB:db},"aisense",now),false);
});
test("a real diagnostic path records successful arithmetic before production use (mock transport)",async()=>{
 const db=await setup("freeagent");db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 const env={...envFor("freeagent"),DB:db};
 const r=await runProviderDiagnostic(env,{fetcher:async()=>Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})});
 assert.equal(r.provider,"freeagent");assert.equal(r.status,"verified");assert.equal(r.answer,42);
 assert.equal(await reserveProvider(env,"freeagent",Date.now()+1000),true);
});

import worker from "../src/worker.mjs";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
test("catalog distinguishes configured keys from live approval and can be read with D1 unavailable",async()=>{
 const env={...base,AION_CLOUDFLARE_PLAN:"paid",AION_VIEW_TOKEN:"view-only",TALOS_API_KEY:"test-secret-value",NVIDIA_API_KEY:"candidate-secret-value",
  DB:{prepare(){throw Error("D1 must not be used")}}};
 assert.equal(scoutKey(env,"talos"),null);
 assert.equal(scoutKey({...env,AION_TALOS_ZERO_SPEND:"confirmed"},"talos"),"test-secret-value");
 const req=(token,method="GET")=>worker.fetch(new Request("https://example.test/api/provider-catalog",{method,headers:{Authorization:"Bearer "+token}}),env,{waitUntil(){}});
 assert.equal((await req("wrong")).status,401);
 assert.equal((await req("view-only","POST")).status,405);
 const response=await req("view-only"),body=await response.json();
 assert.equal(response.status,200);assert.equal(response.headers.get("Cache-Control"),"no-store");
 assert.equal(body.providers.length,Object.keys(scoutProviders).length+researchNames.length+1);const talos=body.providers.find(p=>p.provider==="talos");
 assert.equal(talos.keyPresent,true);assert.equal(talos.freeConfirmed,false);assert.equal(talos.registered,null);assert.equal(talos.ready,null);
 assert.equal(body.candidates.find(p=>p.provider==="nvidia").keyPresent,true);
 assert.ok(!JSON.stringify(body).includes("secret-value"));
 const db=await setup();
 db.sql.exec("DELETE FROM ai_provider_limits WHERE provider='talos'; DELETE FROM ai_infrastructure WHERE provider='talos'; UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 await ensureScoutRegistry(db);await ensureScoutRegistry(db);await syncContracts(db);
 assert.equal(db.sql.prepare("SELECT enabled FROM ai_infrastructure WHERE provider='talos'").get().enabled,0);
 assert.equal(db.sql.prepare("SELECT enabled FROM ai_infrastructure WHERE provider='aisense'").get().enabled,0);
 const missing=scoutCatalog(env,[]);
 assert.equal(missing.providers.find(p=>p.provider==="talos").registered,false);
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0];
 new Function(script);
 const html=runInNewContext(script.split("document.addEventListener('click'")[0]+"\nscoutPanel(catalog)",{catalog:body,matchMedia:()=>({matches:false})});
 for(const name of ["FreeAgent","TalosAPI","Gonka Broker","AetherComputee","AI SENSE","NVIDIA","AIHubMix","Gratuità da confermare","Chiave assente"])assert.ok(html.includes(name),name);
 assert.ok(!html.includes("Operativa · test superato"));assert.ok(!html.includes("secret-value"));
});

test("confirmed accounts enroll automatically but only a successful diagnostic unlocks production",async()=>{
 const db=await setup();
 const env={...base,DB:db,TALOSAPI_API_KEY:"fake-token",AION_TALOS_ZERO_SPEND:"confirmed"};
 assert.equal(await activateAttestedScouts({...env,AION_TALOS_ZERO_SPEND:"no"}),0);
 assert.equal(await activateAttestedScouts(env),1);
 assert.equal(await activateAttestedScouts(env),0);
 assert.equal(db.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='talos'").get().status,"diagnostic_pending");
 assert.equal(await reserveProvider(env,"talos",now),false);
 const r=await runProviderDiagnostic(env,{now:()=>now,fetcher:async(url)=>{assert.equal(url,scoutProviders.talos.url);return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})}});
 assert.equal(r.provider,"talos");assert.equal(r.status,"verified");
 assert.equal(db.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='talos'").get().status,"diagnostic_verified");
 assert.equal(await reserveProvider(env,"talos",now),true);
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0,zero_cost_verified=0 WHERE provider='talos'");
 assert.equal(await activateAttestedScouts(env),0);
 assert.equal(await reserveProvider(env,"talos",now+60000),false);
});
test("conflicting key aliases never guess which account to use",()=>{
 const env={...base,TALOS_API_KEY:"fake-a",TALOSAPI_API_KEY:"fake-b",AION_TALOS_ZERO_SPEND:"confirmed"};
 assert.equal(scoutKey(env,"talos"),null);
 assert.equal(scoutCatalog(env).providers.find(p=>p.provider==="talos").aliasConflict,true);
 assert.equal(scoutKey({...env,AION_TALOS_KEY:"explicit-key"},"talos"),"explicit-key");
});
test("pilot learning reserves production capacity atomically",async()=>{
 const db=await setup("gonka"),env={DB:db,...envFor("gonka")};
 const t=Date.UTC(2026,11,26,10);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run("gonka",new Date(t).toISOString().slice(0,10),new Date(t).toISOString(),scoutProviders.gonka.model);
 assert.equal(await reserveProvider(env,"gonka",t,{keepDaily:1}),true);
 assert.equal(await reserveProvider(env,"gonka",t+60000,{keepDaily:1}),false);
 assert.equal(await reserveProvider(env,"gonka",t+60000),true);
 assert.equal(await reserveProvider(env,"gonka",t+120000),false);
});
test("CLOD calls one free model with its own key and keeps under the published free quota",async()=>{
 const env={...base,CLOD_API_KEY:"fake-token",AION_CLOD_ZERO_SPEND:"confirmed"};let body;
 const p=configuredScoutProviders(env,async(url,o)=>{assert.equal(url,"https://api.clod.io/v1/chat/completions");body=JSON.parse(o.body);return Response.json({choices:[{message:{content:"ok"}}]})}).find(p=>p.id.startsWith("clod:"));
 assert.equal(await p.complete({role:"r",input:"i",maxTokens:9000}),"ok");
 assert.equal(body.model,"clod/gemma-4-31b-it");assert.ok(body.max_tokens<=2000);
 assert.equal(configuredScoutProviders({...env,AION_CLOD_ZERO_SPEND:"no"}).length,0);
});
test("transient transport and invalid diagnostic answers are retried after one minute when admission allows",async()=>{
 const db=await setup("talos");db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 const env={...envFor("talos"),DB:db},t=Date.UTC(2026,11,26,1);let calls=0,answer=()=>new Response("",{status:502});
 const run=at=>runProviderDiagnostic(env,{now:()=>at,fetcher:async()=>{calls++;return answer()}});
 assert.equal((await run(t)).status,"failed");
 db.sql.exec("DELETE FROM ai_provider_backoff");
 assert.equal((await run(t+59999)).status,"no_due_diagnostic");
 answer=()=>Response.json({choices:[{message:{content:'{"answer":41}'}}]});
 assert.equal((await run(t+60000)).error,"invalid_response");
 db.sql.exec("DELETE FROM ai_provider_backoff");
 assert.equal((await run(t+119999)).status,"no_due_diagnostic");
 answer=()=>Response.json({choices:[{message:{content:'{"answer":42}'}}]});
 assert.equal((await run(t+120000)).status,"verified");
 assert.equal(calls,3);
});

test("InferAll uses the current zero-price model, exact routing and a 23-call cap",async()=>{const spec=scoutProviders.inferall;assert.equal(spec.model,"nvidia/nemotron-3.5-lightning-30b-a3b");assert.equal(spec.day,23);let called=0;const [p]=configuredScoutProviders(envFor("inferall"),async(url,o)=>{called++;assert.equal(url,spec.url);assert.equal(o.headers["X-Inferall-Routing"],"exact");assert.equal(JSON.parse(o.body).model,spec.model);return Response.json({choices:[{message:{content:"42"}}]})});assert.equal(await p.complete({role:"test",input:"19+23"}),"42");assert.equal(called,1)});
