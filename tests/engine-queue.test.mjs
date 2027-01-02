import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {queueEngineJob,claimEngineJob,heartbeatEngineJob,completeEngineJob,
 failEngineJob,retryEngineJob,normalizeEngineParams,engineRunnerState,
 storyboardState,storyboardFromBrief,controlPanelRequest,controlSnapshot,
 ENGINE25D_PATH,ENGINE_JOB_LEASE_MS} from "../src/control-panel.mjs";

const jobRow=(db,id)=>db.prepare("SELECT * FROM engine25d_jobs WHERE id=?").bind(id).first();

test("claim in ordine, lease e heartbeat: la coda ha un consumatore",async()=>{
 const db=database();
 const a=await queueEngineJob(db,{title:"Primo"},1000);
 const b=await queueEngineJob(db,{title:"Secondo"},2000);
 assert.match(a.hint,/runner locale/);
 const first=await claimEngineJob(db,{runner:"pc"},3000);
 assert.equal(first.job.id,a.id);
 assert.equal(first.job.attempt,1);
 assert.equal(first.job.lease_until,3000+ENGINE_JOB_LEASE_MS);
 assert.equal(first.queued,1);
 assert.equal((await jobRow(db,a.id)).state,"running");
 const second=await claimEngineJob(db,{runner:"pc"},4000);
 assert.equal(second.job.id,b.id);
 const empty=await claimEngineJob(db,{runner:"pc"},5000);
 assert.equal(empty.job,null);
 const beat=await heartbeatEngineJob(db,{id:a.id,runner:"pc",progress:{phase:"render"}},60000);
 assert.equal(beat.ok,true);
 assert.equal(beat.lease_until,60000+ENGINE_JOB_LEASE_MS);
 assert.equal((await engineRunnerState(db,61000)).online,true);
 assert.equal((await engineRunnerState(db,61000+31000)).online,false);
});

test("lease scaduto: il job torna in coda, dopo 3 tentativi fallisce chiaro",async()=>{
 const db=database();
 const a=await queueEngineJob(db,{title:"Fragile"},0);
 for(let attempt=1;attempt<=3;attempt++){
  const claimed=await claimEngineJob(db,{runner:"pc"},attempt*1000000);
  assert.equal(claimed.job.id,a.id);
  assert.equal(claimed.job.attempt,attempt);
  // Il runner muore: niente heartbeat, il lease scade.
 }
 const after=await claimEngineJob(db,{runner:"pc"},4*1000000);
 assert.equal(after.job,null);
 const row=await jobRow(db,a.id);
 assert.equal(row.state,"failed");
 assert.match(row.error,/tentativi sono finiti/);
 const retried=await retryEngineJob(db,{id:a.id},5000000);
 assert.equal(retried.state,"queued");
 assert.equal((await jobRow(db,a.id)).attempts,0);
});

test("fail rimette in coda fino al terzo tentativo, poi failed con motivo",async()=>{
 const db=database();
 const a=await queueEngineJob(db,{title:"Boom"},0);
 for(let attempt=1;attempt<=3;attempt++){
  await claimEngineJob(db,{runner:"pc"},attempt*1000);
  const out=await failEngineJob(db,{id:a.id,runner:"pc",error:"ffmpeg rotto"},attempt*1000+1);
  assert.equal(out.state,attempt<3?"queued":"failed");
  assert.match(out.error,/ffmpeg rotto/);
 }
 assert.match((await jobRow(db,a.id)).error,/Riprova/);
});

test("complete chiude con riferimento import in Libreria, idempotente",async()=>{
 const db=database();
 const a=await queueEngineJob(db,{title:"Fatto"},0);
 await claimEngineJob(db,{runner:"pc"},1000);
 await assert.rejects(completeEngineJob(db,{id:a.id,import_id:999},2000),/Import not found/);
 const imp=await db.prepare("INSERT INTO video_imports(source,title,filename,bytes,seconds,stored,state,purpose,created_at,updated_at) VALUES('engine25d','Fatto','a.mp4',1234,12,1,'imported','archive',0,0) RETURNING id").first();
 const done=await completeEngineJob(db,{id:a.id,runner:"pc",import_id:imp.id,filename:"a.mp4",bytes:1234,seconds:12},3000);
 assert.equal(done.state,"done");
 assert.equal(done.result.import_id,imp.id);
 const again=await completeEngineJob(db,{id:a.id,runner:"pc",import_id:imp.id},4000);
 assert.equal(again.already,true);
 const snap=await controlSnapshot({DB:db},5000);
 assert.equal(snap.engineJobs[0].state,"done");
 assert.equal(snap.engineJobs[0].result.import_id,imp.id);
 assert.equal(snap.runner.online,true);
});

test("params vecchi normalizzati coi default ENGINE25D",async()=>{
 const db=database();
 // Job accodato da una versione vecchia: pochi campi, uno invalido.
 await db.prepare("INSERT INTO engine25d_jobs(params,created_at,updated_at) VALUES(?,?,?)")
  .bind(JSON.stringify({title:"AION presenta",duration:12,mood:"boh",mode:"presentazione"}),0,0).run();
 const claimed=await claimEngineJob(db,{runner:"pc"},1000);
 assert.equal(claimed.job.params.title,"AION presenta");
 assert.equal(claimed.job.params.mood,"giorno"); // invalido -> default
 assert.equal(claimed.job.params.theme,"vulcano"); // mancante -> default
 assert.deepEqual(claimed.job.params.lines,["Ciao! Sono AION.","Oggi facciamo un video.","Pronti? Via!"]);
 assert.equal(normalizeEngineParams(null).duration,12);
});

test("endpoint: runner reclama e carica, ma non accoda né pubblica",async()=>{
 const db=database();
 const env={DB:db,AION_VIEW_TOKEN:"dash",ENGINE_RUNNER_TOKEN:"runner"};
 const call=(auth,body,path=ENGINE25D_PATH,method="POST")=>controlPanelRequest({env,request:new Request(
  "https://x"+path,{method,headers:auth?{Authorization:"Bearer "+auth,"Content-Type":"application/json"}:{},
   body:body?JSON.stringify(body):undefined})},10000);
 assert.equal((await call(null,{action:"claim"})).status,401);
 assert.equal((await call("runner",{title:"Vietato"})).status,401); // creazione solo dashboard
 assert.equal((await call("runner",{action:"retry",id:1})).status,401);
 assert.equal((await call("runner",{action:"publish"},"/api/video-imports")).status,401);
 assert.equal((await call("dash",{title:"Vero job"})).status,200);
 const claim=await call("runner",{action:"claim",runner:"pc"});
 assert.equal(claim.status,200);
 assert.equal((await claim.json()).job.params.title,"Vero job");
 assert.equal((await call("runner",null,ENGINE25D_PATH,"GET")).status,401); // lettura solo dashboard
});

test("storyboard Workers AI: spento onesto senza verifica quota, tetto giornaliero se acceso",async()=>{
 const db=database();
 const off=storyboardState({DB:db});
 assert.equal(off.available,false);
 assert.match(off.reason,/zero-spesa non è garantita/);
 assert.equal((await storyboardFromBrief({DB:db},{brief:"gara"})).lines,null);
 let calls=0;
 const env={DB:db,AION_STORYBOARD_AI:"true",AION_STORYBOARD_DAILY_CAP:"2",
  AI:{run:async()=>{calls++;return {response:"Ciao!\nPronti?\nVia!"}}}};
 const one=await storyboardFromBrief(env,{brief:"gara vulcano"},1000);
 assert.deepEqual(one.lines,["Ciao!","Pronti?","Via!"]);
 await storyboardFromBrief(env,{brief:"ancora"},2000);
 const capped=await storyboardFromBrief(env,{brief:"troppo"},3000);
 assert.equal(capped.available,false);
 assert.match(capped.reason,/Tetto giornaliero/);
 assert.equal(calls,2); // nessuna chiamata oltre il tetto
});

test("audit3: runner stale non tocca job di un altro runner",async()=>{
 const db=database();
 const a=await queueEngineJob(db,{title:"Proprietà"},0);
 await claimEngineJob(db,{runner:"pc-vero"},1000);
 const beat=await heartbeatEngineJob(db,{id:a.id,runner:"pc-stale"},2000);
 assert.equal(beat.ok,false);assert.match(beat.hint,/altro runner/);
 const fail=await failEngineJob(db,{id:a.id,runner:"pc-stale",error:"boom"},3000);
 assert.equal(fail.ok,false);assert.equal((await jobRow(db,a.id)).state,"running");
 const imp=await db.prepare("INSERT INTO video_imports(source,title,filename,bytes,seconds,stored,state,purpose,created_at,updated_at) VALUES('engine25d','X','x.mp4',1,1,1,'imported','archive',0,0) RETURNING id").first();
 await assert.rejects(completeEngineJob(db,{id:a.id,runner:"pc-stale",import_id:imp.id},4000),/another runner/);
 assert.equal((await jobRow(db,a.id)).state,"running");
 const okBeat=await heartbeatEngineJob(db,{id:a.id,runner:"pc-vero"},5000);
 assert.equal(okBeat.ok,true);
});
