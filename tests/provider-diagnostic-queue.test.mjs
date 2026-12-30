import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {dueDiagnostics,runProviderDiagnostic,recoveryDue} from "../src/provider-diagnostics.mjs";
import {scoutProviders} from "../manager/scout-providers.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";

const now=Date.now(),day=new Date(now).toISOString().slice(0,10),stamp=at=>new Date(at).toISOString();
const base={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes"};
const candidate=(provider,overrides={})=>({provider,eligible:true,score:1,diagnostic_status:"verified",diagnostic_model:"free",diagnostic_day:day,diagnostic_attempted_at:stamp(now-3600000),...overrides});
test("due selection omits verified current models, unavailable quota and live cooldowns, but admits new models and due retries",()=>{
 const rows=[
  candidate("clod"),candidate("kitani",{eligible:false,diagnostic_status:null}),
  candidate("freeagent",{diagnostic_status:null}),candidate("inferall",{diagnostic_model:"old"}),
  candidate("talos",{diagnostic_status:"failed",diagnostic_error:"HTTP 502",diagnostic_attempted_at:stamp(now-4*3600000)}),
  candidate("freeaicom",{diagnostic_status:"failed",diagnostic_error:"HTTP 429",diagnostic_attempted_at:stamp(now-119*60000)}),
  candidate("dlnew",{diagnostic_status:"running",diagnostic_attempted_at:stamp(now-60000)}),candidate("gonka",{diagnostic_status:"deferred",diagnostic_attempted_at:stamp(now-16*60000)}),
  candidate("sealion",{diagnostic_status:"failed",diagnostic_error:"invalid_response",diagnostic_day:"2020-01-01"}),
  candidate("requesty",{diagnostic_status:"failed",diagnostic_error:"invalid_response"}),
  candidate("aether",{diagnostic_status:null})
 ];
 const map=new Map(rows.filter(r=>r.provider!=="aether").map(r=>[r.provider,{id:r.provider+":free"}]));
 assert.deepEqual(dueDiagnostics(rows,map,now),["freeagent","inferall","talos","freeaicom","gonka","requesty","sealion"]);
});
test("previously verified engines need no claim; a newly attested engine is actually tested before production access",async()=>{
 const raw=database();await ensureInfrastructure(raw);await syncIntegrationKnowledge(raw);await syncContracts(raw);
 const names=["clod","kitani","inferall","freeaicom","dlnew","freeagent"];
 const packed=Object.fromEntries(names.map(n=>[n,{key:"mock-test-key",freeOnly:true}]));
 for(const n of names.slice(0,-1)){
  raw.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='diagnostic_verified',successful_calls=100 WHERE provider=?").run(n);
  raw.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(n,day,stamp(now-60000),scoutProviders[n].model);
 }
 raw.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'");
 let claims=0,calls=0;
 const db={...raw,prepare(q){if(q.includes("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model)"))claims++;return raw.prepare(q)}};
 const env={...base,DB:db,AION_SCOUT_KEYS:JSON.stringify(packed)};
 const fetcher=async url=>{calls++;assert.equal(url,scoutProviders.freeagent.url);return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})};
 assert.equal(await reserveProvider(env,"freeagent",now),false);
 assert.equal((await runProviderDiagnostic(env,{now:()=>now,fetcher})).provider,"freeagent");
 assert.equal(raw.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='freeagent'").get().status,"diagnostic_verified");
 assert.equal(claims,1);assert.equal(calls,1);
 assert.equal((await runProviderDiagnostic(env,{now:()=>now+1000,fetcher})).status,"no_due_diagnostic");
 assert.equal(claims,1);assert.equal(calls,1);
 for(const n of names.slice(0,-1))assert.equal(raw.sql.prepare("SELECT successful_calls FROM ai_infrastructure WHERE provider=?").get(n).successful_calls,100);
});

test("recovery probes only a degraded proven free model, once per day, preserving original diagnostic",async()=>{
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 const names=["kitani","inferall","freeaicom","dlnew","clod"];
 const packed=Object.fromEntries(names.map(n=>[n,{key:"mock-test-key",freeOnly:true}]));
 for(const n of names){
  db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='diagnostic_verified',successful_calls=100,failed_calls=6,last_error='input_too_large' WHERE provider=?").run(n);
  db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(n,day,stamp(now-60000),scoutProviders[n].model);
  db.sql.prepare("INSERT INTO ai_daily_usage(provider,day,ok,failed,measured) VALUES(?,?,0,6,0)").run(n,day);
 }
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider IN ('aisense','clod'); UPDATE ai_infrastructure SET last_error='http_401' WHERE provider='dlnew'; UPDATE ai_daily_usage SET ok=5 WHERE provider='freeaicom'");
 db.sql.prepare("INSERT INTO ai_provider_backoff VALUES(?,?,?)").run("inferall",now+3600000,"rate_limit");
 const env={...base,DB:db,AION_SCOUT_KEYS:JSON.stringify(packed)};
 let calls=0;const fetcher=async url=>{calls++;assert.equal(url,scoutProviders.kitani.url);return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})};
 const r=await runProviderDiagnostic(env,{now:()=>now,fetcher});
 assert.equal(r.provider,"kitani");assert.equal(r.status,"verified");assert.equal(r.recovery,true);
 assert.equal(db.sql.prepare("SELECT ok FROM ai_daily_usage WHERE provider='kitani' AND day=?").get(day).ok,1);
 assert.equal(db.sql.prepare("SELECT attempted_at FROM ai_provider_diagnostics WHERE provider='kitani'").get().attempted_at,stamp(now-60000));
 assert.equal(db.sql.prepare("SELECT status FROM ai_provider_recovery_checks WHERE provider='kitani'").get().status,"verified");
 assert.equal((await runProviderDiagnostic(env,{now:()=>now+1000,fetcher})).status,"no_due_diagnostic");
 assert.equal(calls,1);
});
test("failed recovery is counted as failure, preserves original proof and avoids premature retries",async()=>{
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'; UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='diagnostic_verified',successful_calls=5,last_error='invalid_response' WHERE provider='kitani'");
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES('kitani',?,'verified',?,?)").run(day,stamp(now-60000),scoutProviders.kitani.model);
 db.sql.prepare("INSERT INTO ai_daily_usage(provider,day,ok,failed,measured) VALUES('kitani',?,0,3,0)").run(day);
 const env={...base,DB:db,AION_KITANI_KEY:"mock-test-key",AION_KITANI_ZERO_SPEND:"confirmed"};
 let calls=0;const fetcher=async()=>{calls++;return Response.json({choices:[{message:{content:'{"answer":41}'}}]})};
 assert.equal((await runProviderDiagnostic(env,{now:()=>now,fetcher})).error,"invalid_response");
 const usage=db.sql.prepare("SELECT ok,failed FROM ai_daily_usage WHERE provider='kitani' AND day=?").get(day);
 assert.equal(usage.ok,0);assert.equal(usage.failed,4);
 assert.equal(db.sql.prepare("SELECT status FROM ai_provider_diagnostics WHERE provider='kitani'").get().status,"verified");
 assert.equal((await runProviderDiagnostic(env,{now:()=>now+59999,fetcher})).status,"no_due_diagnostic");
 assert.equal(calls,1);
});

test("recovery windows are scoped to state and eligibility, including interrupted claims",()=>{
 const record=(status,age)=>({status,attempted_at:stamp(now-age)});
 assert.equal(recoveryDue(record("failed",60000),now),true);
 assert.equal(recoveryDue(record("failed",59999),now),false);
 assert.equal(recoveryDue(record("running",5*60000),now),true);
 assert.equal(recoveryDue(record("running",4*60000),now),false);
 assert.equal(recoveryDue(record("deferred",60000),now),true);
 assert.equal(recoveryDue(record("deferred",59999),now),false);
 assert.equal(recoveryDue(record("verified",5*3600000),now),false);
 const rows=[candidate("dlnew",{diagnostic_status:"running",diagnostic_attempted_at:stamp(now-6*60000)}),candidate("talos",{diagnostic_status:"failed",diagnostic_error:"HTTP 503",diagnostic_attempted_at:stamp(now-2*3600000)}),candidate("kitani",{eligible:false,diagnostic_status:"running",diagnostic_attempted_at:stamp(now-6*60000)})];
 const map=new Map(rows.map(r=>[r.provider,{id:r.provider+":free"}]));
 assert.deepEqual(new Set(dueDiagnostics(rows,map,now)),new Set(["dlnew","talos"]));
});

test("a stale recovery claim is reclaimed atomically without discarding the proven model",async()=>{
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='aisense'; UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='diagnostic_verified',successful_calls=5,last_error='invalid_response' WHERE provider='kitani'");
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES('kitani',?,'verified',?,?)").run(day,stamp(now-60000),scoutProviders.kitani.model);
 db.sql.prepare("INSERT INTO ai_daily_usage(provider,day,ok,failed,measured) VALUES('kitani',?,0,3,0)").run(day);
 const env={...base,DB:db,AION_KITANI_KEY:"mock-test-key",AION_KITANI_ZERO_SPEND:"confirmed"};
 let calls=0;const bad=async()=>{calls++;return Response.json({choices:[{message:{content:'{"answer":41}'}}]})};
 await runProviderDiagnostic(env,{now:()=>now,fetcher:bad});
 db.sql.prepare("UPDATE ai_provider_recovery_checks SET attempted_at=? WHERE provider='kitani'").run(stamp(now-121*60000));
 const good=async()=>{calls++;return Response.json({choices:[{message:{content:'{"answer":42}'}}],usage:{total_tokens:12}})};
 const r=await runProviderDiagnostic(env,{now:()=>now+1000,fetcher:good});
 assert.equal(r.status,"verified");assert.equal(r.recovery,true);assert.equal(calls,2);
});
