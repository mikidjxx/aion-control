import {readStudioControl} from "./studio.mjs";
import {productionFocus} from "./studio-focus.mjs";
import {RELEASE_SCHEMA} from "./studio-release.mjs";
import {reserveClipStorage,storeClip,abandonClip,CLIP_BYTES} from "./studio-kv-budget.mjs";
import {clipKey} from "./hf-motion.mjs";
import {autorizzaChiamata,fetchGuardato} from "./audit-guard.mjs";
// Voices, 2.5D scenes and editing on Modal, on processors only (integrations/modal/studio_service.py, docs/studio-modal.md).
// The account has no payment method and 30 dollars of computing a month: AION stops by itself at half of them.
export const MODAL_URL="https://mikidjxx--aion-studio.modal.run";
// Modal's prices, read on 27 December 2026: millionths of a dollar a second for one core and for one GiB. Every job takes all its cores and memory.
export const MACHINE=Object.freeze({cores:4,memoryMib:8192,maxSeconds:1800}),CORE=13.1,GIB=2.22;
export const RATE=MACHINE.cores*CORE+MACHINE.memoryMib/1024*GIB,WORST=Math.ceil(MACHINE.maxSeconds*RATE),MONTH_CAP=15000000;
// Seconds counted for starting and closing the machine, which the job itself cannot measure.
const AROUND=30,LOST_MS=(MACHINE.maxSeconds+300)*1000,REFUSED_MS=30*60000,TRIES=2;
export const MODAL_SCHEMA=[
 "CREATE TABLE IF NOT EXISTS studio_modal_runs(id TEXT PRIMARY KEY,month TEXT NOT NULL,kind TEXT NOT NULL,episode INTEGER NOT NULL,name TEXT NOT NULL,state TEXT NOT NULL,cost INTEGER NOT NULL,seconds REAL,film_seconds REAL,error TEXT,pass TEXT NOT NULL,started_at INTEGER NOT NULL,ended_at INTEGER)",
 "CREATE TABLE IF NOT EXISTS studio_scene_jobs(episode INTEGER NOT NULL,name TEXT NOT NULL,state TEXT NOT NULL,tries INTEGER NOT NULL DEFAULT 0,error TEXT,updated_at INTEGER NOT NULL,PRIMARY KEY(episode,name))"
];
const hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join(""),bytes=s=>new TextEncoder().encode(s);
export async function sign(key,text){
 return hex(await crypto.subtle.sign("HMAC",await crypto.subtle.importKey("raw",bytes(key),{name:"HMAC",hash:"SHA-256"},false,["sign"]),bytes(text)));
}
export const gateKey=secret=>sign(secret,"aion-studio-gate-v1");
export const sceneKey=(episode,name)=>"clip:scene:"+episode+":"+name;
const setup=db=>db.batch(MODAL_SCHEMA.map(s=>db.prepare(s)));
const month=now=>new Date(now).toISOString().slice(0,7);
// A scene authored for the 2.5D engine: it waits here until Modal makes it.
export async function queueScene(env,episode,name,data,now=Date.now()){
 if(!data||data.byteLength<20||data.byteLength>CLIP_BYTES)throw Error("scene_size");
 await setup(env.DB);
 if(await env.DB.prepare("SELECT 1 FROM studio_scene_jobs WHERE episode=? AND name=? AND state='running'").bind(episode,name).first())throw Error("scene_running");
 const key=sceneKey(episode,name);
 await abandonClip(env,key).catch(()=>{});
 if(!await reserveClipStorage(env,key,now))throw Error("scene_no_room");
 await storeClip(env,key,data);
 await env.DB.prepare("INSERT OR REPLACE INTO studio_scene_jobs(episode,name,state,updated_at) VALUES(?,?,'waiting',?)").bind(episode,name,now).run();
}
export const readScene=(env,episode,name)=>env.VIDEO.get(sceneKey(episode,name),"arrayBuffer");
export async function storeScene(env,episode,name,film,now=Date.now()){
 if(film.byteLength<1000||new TextDecoder().decode(film.slice(4,8))!=="ftyp")throw Error("not_a_film");
 const key=clipKey(episode,name);
 await abandonClip(env,key).catch(()=>{});
 if(!await reserveClipStorage(env,key,now))throw Error("scene_no_room");
 await storeClip(env,key,film);
}
// A rendered report is not a delivered film. A short-lived Modal container may disappear after
// reporting QA but before its upload finishes. Keep the approved drawings and reopen that job.
const delivered="EXISTS(SELECT 1 FROM studio_releases r WHERE r.episode=studio_episodes.id AND (r.state='published' OR (r.stored=1 AND r.state<>'loading')))";
async function editSettlement(db,run,error,now){
 if(!["edit","montage"].includes(run.kind))return {error,writes:[]};
 await db.prepare(RELEASE_SCHEMA[0]).run();
 const row=await db.prepare("SELECT stage,"+delivered+" delivered FROM studio_episodes WHERE id=?").bind(run.episode).first();
 if(row?.stage==="ready"&&row.delivered)return {error:null,writes:run.kind==="montage"?[db.prepare("UPDATE studio_episodes SET error=NULL,next_at=0,updated_at=? WHERE id=? AND stage='ready'").bind(now,run.episode)]:[]};
 const why=error??(row?.stage==="ready"?"video_not_delivered":"render_not_accepted");
 const writes=row?.stage==="ready"?[db.prepare("UPDATE studio_episodes SET stage=?,error=?,next_at=?,updated_at=? WHERE id=? AND stage='ready' AND NOT "+delivered).bind(run.kind==="montage"?"ready":"render",why,now+REFUSED_MS,now,run.episode)]:[];
 return {error:why,writes};
}
// The job says how long it took. Without this message the whole reservation stays counted.
export async function modalDone(env,x,now=Date.now()){
 const db=env.DB,run=await db.prepare("SELECT * FROM studio_modal_runs WHERE id=? AND state='running'").bind(String(x.run)).first();
 if(!run)return false;
 const known=typeof x.seconds==="number"&&Number.isFinite(x.seconds)&&x.seconds>=0;
 const {error,writes}=await editSettlement(db,run,x.error?String(x.error).slice(0,200):null,now);
 const cost=known?Math.min(WORST,Math.ceil((x.seconds+AROUND)*RATE)):run.cost;
 await db.batch([db.prepare("UPDATE studio_modal_runs SET state=?,cost=?,seconds=?,film_seconds=?,error=?,ended_at=? WHERE id=?").bind(error?"failed":"done",cost,known?x.seconds:null,Number.isFinite(x.film_seconds)?x.film_seconds:null,error,now,run.id),
  db.prepare("DELETE FROM studio_pass WHERE hash=?").bind(run.pass),...settle(db,run,error,now),...writes]);
 if(run.kind==="scene"&&!error){await env.VIDEO.delete(sceneKey(run.episode,run.name)).catch(()=>{});await abandonClip(env,sceneKey(run.episode,run.name)).catch(()=>{})}
 return true;
}
const settle=(db,run,error,now)=>run.kind==="scene"?[db.prepare("UPDATE studio_scene_jobs SET state=CASE WHEN ? IS NULL THEN 'done' WHEN tries>=? THEN 'failed' ELSE 'waiting' END,error=?,updated_at=? WHERE episode=? AND name=?").bind(error,TRIES,error,now,run.episode,run.name)]:[];
export async function modalUsage(db,now=Date.now()){
 await setup(db);
 const r=await db.prepare("SELECT COUNT(*) jobs,COALESCE(SUM(cost),0) spent,COALESCE(SUM(seconds),0) seconds,COALESCE(SUM(film_seconds),0) film_seconds FROM studio_modal_runs WHERE month=?").bind(month(now)).first();
 return {...r,cap:MONTH_CAP,worst:WORST};
}
// Refuse to reserve a compute job before its input contract is complete. Missing images are a
// recoverable production stage, not a render failure or a reason to burn the month's credits.
async function editPreflight(db,job,now){
 let b;try{b=JSON.parse(job.body)}catch{b=null}
 const lines=b?.copione?.battute,scenes=b?.tavole?.scene,sound=b?.suono?.righe,edit=b?.montaggio?.scene;
 const stage=!b||typeof b!=="object"||Array.isArray(b)?null:!b.idea?.ospite?"idea":!Array.isArray(lines)||!lines.length||lines.length>80?"script":!Array.isArray(scenes)||scenes.length!==lines.length?"board":!Array.isArray(sound)||sound.length!==lines.length||!b.suono?.musica?"sound":!Array.isArray(edit)||edit.length!==lines.length?"edit":!b.uscita?"meta":null;
 if(!b||typeof b!=="object"||Array.isArray(b)){
  await db.prepare("UPDATE studio_episodes SET error='render_material_corrupt',next_at=?,updated_at=? WHERE id=? AND stage='render' AND updated_at=?").bind(now+REFUSED_MS,now,job.episode,job.updated_at).run();
  return {did:"nothing",why:"render_material_corrupt",episode:job.episode};
 }
 if(stage){
  const stages=["idea","script","board","sound","edit","meta","draw","move"],keys={idea:"idea",script:"copione",board:"tavole",sound:"suono",edit:"montaggio",meta:"uscita"};
  const from=stages.indexOf(stage);
  for(const name of stages.slice(from)){if(keys[name])delete b[keys[name]];if(b.controlli)delete b.controlli[name];if(b.feedback&&name!==stage)delete b.feedback[name]}
  if(from<=2){delete b.disegni;delete b.mosse;delete b.draw_router}
  else if(b.mosse)delete b.mosse;
  await db.prepare("UPDATE studio_episodes SET stage=?,body=?,tries=0,next_at=0,error='render_material_incomplete',updated_at=? WHERE id=? AND stage='render' AND updated_at=?").bind(stage,JSON.stringify(b),now,job.episode,job.updated_at).run();
  return {did:"recovered",why:"render_material_incomplete",episode:job.episode,stage};
 }
 const names=lines.map((_,i)=>"s"+String(i+1).padStart(2,"0"));
 const present=new Set((await db.prepare("SELECT name FROM studio_media WHERE episode=? AND part=0").bind(job.episode).all()).results.map(x=>x.name));
 const missing=names.filter(name=>!present.has(name));
 if(!missing.length)return null;
 for(const name of missing){delete (b.disegni??={})[name];delete (b.mosse??={})[name]}
 if(b.controlli){delete b.controlli.draw;delete b.controlli.move}
 await db.prepare("UPDATE studio_episodes SET stage='draw',body=?,tries=0,next_at=0,error=?,updated_at=? WHERE id=? AND stage='render' AND updated_at=?").bind(JSON.stringify(b),"missing_approved_picture:"+missing[0],now,job.episode,job.updated_at).run();
 return {did:"recovered",why:"missing_approved_picture",episode:job.episode,missing:missing.length};
}
// One turn of the minute clock: at most one job on Modal at any time, and never one that the month's cap could not pay to its last second.
export async function modalTick(env,{now=Date.now(),fetcher=fetch}={}){
 // Guard audit prima di tutto: Modal e vietato sempre, nessun job riservato.
 const gate=autorizzaChiamata("modal");if(!gate.ok)return {did:"nothing",why:"audit_guard",error:gate.motivo};
 fetcher=fetchGuardato(fetcher);
 const db=env.DB;
 if(!db||!env.VIDEO||!env.MODAL_TOKEN_SECRET||env.AION_MODAL==="false"||env.AION_STUDIO==="false"||env.AION_PAUSED==="true")return {did:"nothing",why:"off"};
 const {mode}=await readStudioControl(db);if(mode==="paused")return {did:"nothing",why:"paused"};
 await setup(db);
 const open=await db.prepare("SELECT * FROM studio_modal_runs WHERE state='running' ORDER BY started_at LIMIT 1").first();
 if(open&&now-open.started_at<LOST_MS)return {did:"nothing",why:"running"};
 if(open){const recovery=await editSettlement(db,open,"No answer",now);await db.batch([db.prepare("UPDATE studio_modal_runs SET state='lost',error='No answer',ended_at=? WHERE id=?").bind(now,open.id),db.prepare("DELETE FROM studio_pass WHERE hash=?").bind(open.pass),...settle(db,open,"No answer",now),...recovery.writes]);}
 if(await db.prepare("SELECT 1 FROM studio_modal_runs WHERE state='refused' AND started_at>? LIMIT 1").bind(now-REFUSED_MS).first())return {did:"nothing",why:"refused"};
 const focus=await productionFocus(db,{initialize:true});
 const episode=focus?.episode??null;
 // A ready report cannot release this project until every part is received.
 // Legacy presentation -2 has no script/drawings; reuse its seven existing clips, never regenerate them.
 let job=null;
 if(mode!=="learning"&&focus?.stage==="ready"){
  if(focus.next_at>now||(focus.release_state==="loading"&&focus.release_updated>now-LOST_MS))return {did:"nothing",why:"delivery_in_progress",episode};
  if(focus.presentation&&episode===-2&&focus.title==="The Last Escape"){
   const expected=Array.from({length:7},(_,i)=>"s"+String(i+1).padStart(2,"0"));
   let ready=[];try{ready=(await db.prepare("SELECT name FROM studio_clip_jobs WHERE episode=? AND state='ready'").bind(episode).all()).results.map(x=>x.name)}catch(e){if(!/no such table/i.test(String(e?.message)))throw e}
   if(!expected.every(name=>ready.includes(name))){
    await db.prepare("UPDATE studio_episodes SET error='recovery_clips_missing',next_at=? WHERE id=? AND stage='ready'").bind(now+600000,episode).run();
    return {did:"nothing",why:"recovery_clips_missing",episode};
   }
   if(typeof env.VIDEO.list==="function"){
    const listed=await env.VIDEO.list({prefix:"clip:"+episode+":",limit:100});
    const names=new Set(listed.keys.map(x=>x.name));
    if(!expected.every(name=>names.has(clipKey(episode,name)))){
     await db.prepare("UPDATE studio_episodes SET error='recovery_clip_storage_missing',next_at=? WHERE id=? AND stage='ready'").bind(now+600000,episode).run();
     return {did:"nothing",why:"recovery_clip_storage_missing",episode};
    }
   }
   const failures=await db.prepare("SELECT COUNT(*) n FROM studio_modal_runs WHERE kind='montage' AND episode=? AND state IN ('failed','lost')").bind(episode).first();
   if(failures.n>=TRIES)return {did:"nothing",why:"recovery_attempts_exhausted",episode};
   job={episode,name:"",kind:"montage"};
  }else if(!focus.presentation){
   // A previous workshop may have died after QA and before the first upload.
   // Preserve the approved inputs, and let normal preflight recover any missing material.
   const reopened=await db.prepare("UPDATE studio_episodes SET stage='render',error='video_not_delivered',next_at=0,updated_at=? WHERE id=? AND stage='ready' AND updated_at<=? AND NOT "+delivered).bind(now,episode,now-LOST_MS).run();
   return {did:reopened.meta?.changes?"recovered":"nothing",why:"video_not_delivered",episode};
  }else return {did:"nothing",why:"presentation_delivery_required",episode};
 }
 if(!job&&(!focus||episode!=null&&["draw","move","render"].includes(focus.stage)))
  job=await db.prepare("SELECT episode,name,'scene' kind FROM studio_scene_jobs WHERE state='waiting' AND NOT EXISTS(SELECT 1 FROM studio_episodes e WHERE e.id=studio_scene_jobs.episode AND e.stage='stopped') AND (? IS NULL OR episode=?) ORDER BY updated_at,name LIMIT 1").bind(episode,episode).first();
 if(!job&&mode!=="learning"&&focus?.stage==="render")
  job=await db.prepare("SELECT id episode,'' name,'edit' kind,body,updated_at FROM studio_episodes e WHERE id=? AND stage='render' AND next_at<=? AND (SELECT COUNT(*) FROM studio_modal_runs r WHERE r.kind='edit' AND r.episode=e.id AND r.state IN ('failed','lost'))<?").bind(episode,now,TRIES).first();
 if(!job)return {did:"nothing",why:"no_job"};
 if(job.kind==="edit"){const preflight=await editPreflight(db,job,now);if(preflight)return preflight}
 const run=crypto.randomUUID(),pass=hex(crypto.getRandomValues(new Uint8Array(32))),hash=hex(await crypto.subtle.digest("SHA-256",bytes(pass)));
 const kept=await db.prepare("INSERT INTO studio_modal_runs(id,month,kind,episode,name,state,cost,pass,started_at) SELECT ?,?,?,?,?,'running',?,?,? WHERE NOT EXISTS(SELECT 1 FROM studio_modal_runs WHERE state='running') AND (SELECT COALESCE(SUM(cost),0) FROM studio_modal_runs WHERE month=?)+?<=?")
  .bind(run,month(now),job.kind,job.episode,job.name,WORST,hash,now,month(now),WORST,MONTH_CAP).run();
 if(kept.meta?.changes!==1)return {did:"nothing",why:"month_cap"};
 await db.batch([db.prepare("DELETE FROM studio_pass WHERE until<=?").bind(now),db.prepare("INSERT INTO studio_pass VALUES(?,?)").bind(hash,now+LOST_MS),
  ...(job.kind==="scene"?[db.prepare("UPDATE studio_scene_jobs SET state='running',tries=tries+1,updated_at=? WHERE episode=? AND name=?").bind(now,job.episode,job.name)]:[])]);
 const text=JSON.stringify({at:Date.now()>now?Date.now():now,run,kind:job.kind,episode:job.episode,name:job.name,pass});
 let answer=null,status=0;
 try{const r=await fetcher(MODAL_URL,{method:"POST",redirect:"error",headers:{"Content-Type":"application/json"},body:JSON.stringify({text,signature:await sign(await gateKey(env.MODAL_TOKEN_SECRET),text)}),signal:AbortSignal.timeout(50000)});status=r.status;answer=await r.json()}catch{}
 if(answer?.ok===true)return {did:"started",kind:job.kind,episode:job.episode,name:job.name};
 // Without a readable answer the job may have started: it stays counted until it reports or its time is over. A clear refusal cost nothing.
 if(answer?.ok!==false&&!(status>=400&&status<500))return {did:"asked",why:"no_answer"};
 await db.batch([db.prepare("UPDATE studio_modal_runs SET state='refused',cost=0,error=?,ended_at=? WHERE id=?").bind("Modal "+status,now,run),db.prepare("DELETE FROM studio_pass WHERE hash=?").bind(hash),
  ...(job.kind==="scene"?[db.prepare("UPDATE studio_scene_jobs SET state='waiting',tries=tries-1,error=?,updated_at=? WHERE episode=? AND name=?").bind("Modal "+status,now,job.episode,job.name)]:[])]);
 return {did:"refused",status};
}

