import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {scoutProviders} from "../manager/scout-providers.mjs";
import {configuredProviders} from "../manager/routes.mjs";
import {openDesk} from "../src/studio.mjs";
import {eligibleRaptorProviders} from "../src/raptor-chat.mjs";
const now=Date.now(),base={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes"};
const envFor=name=>({...base,AION_SCOUT_KEYS:JSON.stringify({[name]:{key:"fake",freeOnly:true}})});
for(const name of ["kitani","freeaicom","dlnew","inferall"]){
 test("Studio and Raptor can access "+name+" only through the verified free route",async()=>{
  const db=database();await ensureInfrastructure(db);await syncContracts(db);await syncIntegrationKnowledge(db);
  const env={...envFor(name),DB:db};
  db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(name);
  let calls=0;
  const fetcher=async(url,init)=>{calls++;assert.equal(url,scoutProviders[name].url);assert.equal(JSON.parse(init.body).model,scoutProviders[name].model);return Response.json({choices:[{message:{content:'{"ok":true}'}}],usage:{total_tokens:12}})};
  const desk=()=>openDesk(env,{}, {fetcher,clock:()=>now});
  assert.equal(await (await desk()).ask("sceneggiatore","test",{},JSON.parse),null);assert.equal(calls,0);
  db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(name,new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders[name].model);
  const result=await (await desk()).ask("sceneggiatore","test",{},JSON.parse);
  assert.deepEqual(result,{value:{ok:true},engine:name});assert.equal(calls,1);
  assert.ok(eligibleRaptorProviders(env,configuredProviders).some(p=>p.id.startsWith(name+":")));
  assert.equal(eligibleRaptorProviders({...env,["AION_"+name.toUpperCase()+"_ZERO_SPEND"]:"no"},configuredProviders).length,0);
 });
}

test("Studio ignores turn index and falls back on a failed best engine for the task",async()=>{
 const db=database();await ensureInfrastructure(db);await syncContracts(db);await syncIntegrationKnowledge(db);
 const names=["kitani","freeaicom"],env={...base,DB:db,AION_SCOUT_KEYS:JSON.stringify(Object.fromEntries(names.map(n=>[n,{key:"fake",freeOnly:true}])))};
 for(const n of names){
  db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(n);
  db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(n,new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders[n].model);
 }
 const calls=[],fetcher=async url=>{
  calls.push(url);if(url===scoutProviders.kitani.url&&calls.length===2)return new Response("",{status:429});
  return Response.json({choices:[{message:{content:'{"ok":true}'}}],usage:{total_tokens:12}});
 };
 let clock=now;
 const desk=await openDesk(env,{sceneggiatore:{engines:{kitani:[10,10,10],freeaicom:[1,1,1]}}},{fetcher,clock:()=>clock});
 assert.equal((await desk.ask("sceneggiatore","test",{},JSON.parse,{turn:1})).engine,"kitani");
 assert.equal(await desk.ask("sceneggiatore","test",{},JSON.parse,{turn:2}),null);
 clock+=59999;assert.equal(await desk.ask("sceneggiatore","test",{},JSON.parse,{turn:2}),null);assert.equal(calls.length,2);
 clock++;assert.equal((await desk.ask("sceneggiatore","test",{},JSON.parse,{turn:2})).engine,"freeaicom");
 assert.deepEqual(calls,[scoutProviders.kitani.url,scoutProviders.kitani.url,scoutProviders.freeaicom.url]);
});

test("Studio capability and recent role evaluation change ranking before reservation",async()=>{
 const db=database();await ensureInfrastructure(db);await syncContracts(db);await syncIntegrationKnowledge(db);
 const names=["kitani","freeaicom"],env={...base,DB:db,AION_HORDE_ENABLED:"true",AION_SCOUT_KEYS:JSON.stringify(Object.fromEntries(names.map(n=>[n,{key:"fake",freeOnly:true}])))};
 for(const n of [...names,"ai_horde"]){
  db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(n);
  if(n!=="ai_horde")db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(n,new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders[n].model);
 }
 const calls=[],fetcher=async url=>{
  calls.push(url);return Response.json({choices:[{message:{content:'{"ok":true}'}}],usage:{total_tokens:12}});
 };
 const desk=await openDesk(env,{sceneggiatore:{engines:{kitani:[9,9,9],freeaicom:[8,8,8],ai_horde:[10,10,10]}}},{fetcher,clock:()=>now});
 assert.equal((await desk.ask("sceneggiatore","test",{},JSON.parse)).engine,"kitani");
 desk.mark("sceneggiatore","kitani",4);desk.mark("sceneggiatore","kitani",4);desk.mark("sceneggiatore","kitani",4);
 assert.equal((await desk.ask("sceneggiatore","test",{},JSON.parse)).engine,"freeaicom");
 assert.equal(await desk.ask("image","test",{},JSON.parse),null);
 assert.deepEqual(calls,[scoutProviders.kitani.url,scoutProviders.freeaicom.url]);
 assert.equal(db.sql.prepare("SELECT COUNT(*) n FROM provider_quota WHERE provider='ai_horde'").get().n,0);
});

test("short writer prefers verified Groq, preserves its 60-second failure rotation and fallback",async()=>{
 const db=database();await ensureInfrastructure(db);await syncContracts(db);await syncIntegrationKnowledge(db);
 const env={...envFor("kitani"),DB:db,GROQ_API_KEY:"fake",AION_GROQ_FREE_VERIFIED:"true",AION_GROQ_ZERO_SPEND:"confirmed",AION_GROQ_MODEL:"openai/gpt-oss-120b",AION_GROQ_ENABLED:"true"};
 for(const n of ["groq","kitani"])db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(n);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES('kitani',?,'verified',?,?)").run(new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders.kitani.model);
 let clock=now;const calls=[];
 const fetcher=async url=>{
  calls.push(url);
  if(url.includes("groq.com"))return new Response("",{status:429});
  return Response.json({choices:[{message:{content:'{"ok":true}'}}],usage:{total_tokens:12}});
 };
 const desk=await openDesk(env,{sceneggiatore:{engines:{kitani:[10,10,10],groq:[4,4,4]}}},{fetcher,clock:()=>clock,shortScriptScope:55});
 assert.equal(await desk.ask("sceneggiatore","short",{},JSON.parse),null);
 assert.equal(calls.length,1);assert.ok(calls[0].includes("groq.com"));
 clock+=59999;assert.equal(await desk.ask("sceneggiatore","short",{},JSON.parse),null);
 clock++;assert.equal((await desk.ask("sceneggiatore","short",{},JSON.parse)).engine,"kitani");
 assert.equal(calls.length,2);
});

test("the actual writer desk prefers a viable complete short combo over a standalone writer",async()=>{
 const db=database();await ensureInfrastructure(db);await syncContracts(db);await syncIntegrationKnowledge(db);
 const env={...envFor("kitani"),DB:db,GROQ_API_KEY:"fake",AION_GROQ_FREE_VERIFIED:"true",AION_GROQ_ZERO_SPEND:"confirmed",AION_GROQ_MODEL:"openai/gpt-oss-120b",AION_GROQ_ENABLED:"true"};
 for(const n of ["groq","kitani"])db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(n);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES('kitani',?,'verified',?,?)").run(new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders.kitani.model);
 const body={},calls=[];
 const fetcher=async url=>{calls.push(url);return Response.json({choices:[{message:{content:'{"ok":true}'}}],usage:{total_tokens:12}})};
 const desk=await openDesk(env,{},{fetcher,clock:()=>now,shortScriptScope:88,comboContext:{scope:88,stage:"script",body,available:{image:["Sogni"],motion:["huggingface"]}}});
 assert.equal((await desk.ask("sceneggiatore","short",{},JSON.parse)).engine,"kitani");
 assert.equal(body.short_combo.id,"kitani-sogni-hf");assert.equal(calls.length,1);
});
