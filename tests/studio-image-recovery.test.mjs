import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {PIXELSTER_MODEL,pixelsterDiagnosticDue,runStudioMediaDiagnostic} from "../src/studio-media-providers.mjs";
const now=1700000000000;
test("PixelSter recovers explicit 5xx after five minutes, respecting actual provider cooldown",()=>{
 const row={model:PIXELSTER_MODEL,state:"failed",error:"HTTP 503",updated_at:now-300000};
 assert.equal(pixelsterDiagnosticDue(row,now),true);
 assert.equal(pixelsterDiagnosticDue(row,now,now+1),false);
 assert.equal(pixelsterDiagnosticDue({...row,error:"HTTP 403"},now),false);
 assert.equal(pixelsterDiagnosticDue({...row,error:"HTTP 429"},now),false);
 assert.equal(pixelsterDiagnosticDue({...row,error:"media_request_failed"},now),false);
 assert.equal(pixelsterDiagnosticDue({...row,state:"verified"},now),false);
});
test("image-only recovery retries 503 but never dispatches when cooling or over local cap",async()=>{
 const sql=new DatabaseSync(":memory:");
 const db={prepare(q){const prepare=args=>({first:async()=>sql.prepare(q).get(...args),all:async()=>({results:sql.prepare(q).all(...args)}),run:async()=>({meta:sql.prepare(q).run(...args)})});return {...prepare([]),bind:(...args)=>prepare(args)}},batch:async l=>Promise.all(l.map(x=>x.run()))};
 const env={DB:db,AION_PIXELSTER_ENABLED:"true"};let called=0;
 const options={clock:()=>now,imageOnly:true,fetcher:async()=>{called++;return new Response("",{status:503})}};
 assert.equal((await runStudioMediaDiagnostic(env,options)).state,"failed");
 sql.prepare("UPDATE studio_media_checks SET updated_at=?").run(now-300000);
 sql.prepare("UPDATE studio_pixelster_budget SET last_at=?").run(now-300000);
 sql.exec("INSERT INTO studio_provider_cooldowns VALUES('pixelster',"+(now+50000)+")");
 assert.equal((await runStudioMediaDiagnostic(env,options)).state,"no_due_media");assert.equal(called,1);
 sql.exec("UPDATE studio_provider_cooldowns SET until_at=0");
 assert.equal((await runStudioMediaDiagnostic(env,options)).state,"failed");assert.equal(called,2);
 sql.prepare("UPDATE studio_media_checks SET updated_at=?").run(now-300000);
 sql.exec("UPDATE studio_pixelster_budget SET used=6,last_at=0");
 assert.equal((await runStudioMediaDiagnostic(env,options)).state,"deferred");assert.equal(called,2);
 sql.close();
});

test("Sogni may retry only a known terminal workflow, with account checks before a new submit",async()=>{
 const {sogniTerminalRetry}=await import("../src/studio-media-providers.mjs");
 const {SOGNI_MODEL}=await import("../src/sogni-image.mjs");
 const at=now+3*3600000,old={model:SOGNI_MODEL,state:"failed",error:"sogni_workflow_failed",updated_at:now};
 assert.equal(sogniTerminalRetry(old,at),true);
 assert.equal(sogniTerminalRetry({...old,error:"sogni_request_failed"},at),false);
 assert.equal(sogniTerminalRetry({...old,error:"sogni_unsafe_funding"},at),false);
 assert.equal(sogniTerminalRetry(old,now+60000),false);
 const sql=new DatabaseSync(":memory:");const db={prepare(q){const prepare=args=>({first:async()=>sql.prepare(q).get(...args),all:async()=>({results:sql.prepare(q).all(...args)}),run:async()=>({meta:sql.prepare(q).run(...args)})});return {...prepare([]),bind:(...args)=>prepare(args)}},batch:async l=>Promise.all(l.map(x=>x.run()))};
 const prior="diag-"+new Date(now).toISOString().slice(0,10);
 const env={DB:db,AION_SOGNI_FREE_ONLY:"true",SOGNI_API_KEY:"fixture"};
 // Disabled image-only background diagnostics must not call a provider.
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>at,imageOnly:true,imageBackground:false})).state,"no_due_media");
 sql.exec("CREATE TABLE studio_sogni_jobs(id TEXT PRIMARY KEY,state TEXT NOT NULL,workflow TEXT,started_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,error TEXT)");
 sql.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at,error) VALUES('sogni_image',?,'failed',?,?,'sogni_workflow_failed')").run(SOGNI_MODEL,now,now);
 sql.prepare("INSERT INTO studio_sogni_jobs VALUES(?,'failed','terminal',?,?,'sogni_workflow_failed')").run(prior,now,now);
 const paths=[];
 const r=await runStudioMediaDiagnostic(env,{clock:()=>at,imageOnly:true,fetcher:async(url,request)=>{
  paths.push([new URL(url).pathname,request.method]);
  // Invalid funding response: do not call render or quote, and record a new durable failure.
  return Response.json({});
 }});
 assert.equal(r.id,"sogni_image");assert.equal(r.error,"sogni_unsafe_funding");
 assert.deepEqual(paths,[["/v4/account/balance","GET"],["/v1/subscriptions/status","GET"]]);
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>at+7200000,imageOnly:true,fetcher:async()=>{throw Error("unexpected request")}})).state,"no_due_media");
 sql.close();
});

test("repeated Horde IP refusals can rest only Horde for two hours without shortening the server delay",async()=>{
 const {MEDIA_HEALTH_SCHEMA,mediaFailure,mediaCooldown}=await import("../src/studio-provider-health.mjs");
 const sql=new DatabaseSync(":memory:");sql.exec(MEDIA_HEALTH_SCHEMA+"; CREATE TABLE studio_provider_cooldowns(provider TEXT PRIMARY KEY,until_at INTEGER NOT NULL)");
 const db={prepare(q){const prepare=args=>({first:async()=>sql.prepare(q).get(...args),run:async()=>({meta:sql.prepare(q).run(...args)})});return {...prepare([]),bind:(...args)=>prepare(args)}},batch:async l=>Promise.all(l.map(x=>x.run()))};
 for(let i=0;i<3;i++)await mediaFailure(db,"horde",now+i*60000,60000,7200000);
 assert.equal(await mediaCooldown(db,"horde"),now+120000+7200000);
 assert.equal(await mediaCooldown(db,"pixelster"),0);
 await mediaFailure(db,"horde",now+180000,10800000,7200000);
 assert.equal(await mediaCooldown(db,"horde"),now+180000+10800000);
 sql.close();
});

test("Sogni text-only fallback never replaces selected portraits or bypasses normal reference-capable path",async()=>{
 const {sogniSceneEligible}=await import("../src/studio.mjs");
 const scene={chi:["original character"]};
 assert.equal(sogniSceneEligible(scene,{},false),false);
 assert.equal(sogniSceneEligible(scene,{},true),true);
 assert.equal(sogniSceneEligible(scene,{chosen:true},true),false);
 assert.equal(sogniSceneEligible({chi:[]},{},false),true);
});
