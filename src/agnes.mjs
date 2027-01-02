import {shortFormat,shortComboChoice} from "./studio-adaptive.mjs";
import {pixelsterAvailability,pixelsterVideo,pixelsterVideoReady} from "./pixelster.mjs";
import {selectCircularProvider,completeCircularProvider,nextCircleAt} from "../manager/circular-provider-router.mjs";
import {zeroGPUAdmission} from "./zerogpu-controller.mjs";
import {productionFocus} from "./studio-focus.mjs";
import {reserveClipStorage,storeClip,abandonClip,CLIP_BYTES} from "./studio-kv-budget.mjs";
import {moveScene,moveLtxScene,moveLtxFastScene,HF_LTX_SECONDS,HF_LTX_FAST_SECONDS,readQuota,quotaRest} from "./hf-motion.mjs";
import {hfMotionBudget,hfQuotaAvailable,runSecondLane} from "./studio-motion-queue.mjs";
import {autorizzaChiamata,fetchGuardato,guardCommerciale} from "./audit-guard.mjs";
// Moving scenes with Agnes AI: agnes-video-2.5-flash, from a drawing to a clip of 4 to 12 seconds, 720x1280. The model costs $0 a second "for a limited
// time" (page read on 27 December 2026), and the account has no payment method. Only this model is ever asked for: the one without "flash" is paid.
// The offer has no end date, so FREE_READ says until when that reading is trusted: later nothing is asked before somebody reads the price again.
export const AGNES_MODEL="agnes-video-2.5-flash",AGNES_API="https://apihub.agnes-ai.com",FREE_READ=Date.UTC(2027,0,11);
export const FRAME_PATH="/api/studio/frame/";
const FRAME_MS=2*3600000,FRAMES="CREATE TABLE IF NOT EXISTS studio_frames (id TEXT PRIMARY KEY,data TEXT NOT NULL,until INTEGER NOT NULL)";
const failed=(why,says,key)=>Object.assign(Error(why),{says:String(says??"").replaceAll(key||"\0","(key)").replace(/\bsk-\S+/g,"(key)").replace(/\s+/g," ").trim().slice(0,300)});
const bytesOf=b64=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
// Agnes AI reads the drawing from an address: a long random one, open for two hours, that holds only that drawing.
export async function publishFrame(db,data,now=Date.now()){
 const id=[...crypto.getRandomValues(new Uint8Array(16))].map(x=>x.toString(16).padStart(2,"0")).join("");
 await db.prepare(FRAMES).run();
 await db.batch([db.prepare("DELETE FROM studio_frames WHERE until<=?").bind(now),db.prepare("INSERT INTO studio_frames VALUES(?,?,?)").bind(id,data,now+FRAME_MS)]);
 return FRAME_PATH+id+".jpg";
}
export async function serveFrame({env,request},now=Date.now()){
 const none=()=>new Response("Not found",{status:404,headers:{"Cache-Control":"no-store"}}),id=/^([0-9a-f]{32})\.jpg$/.exec(new URL(request.url).pathname.slice(FRAME_PATH.length))?.[1];
 if(!id||!["GET","HEAD"].includes(request.method))return none();
 let row;try{row=await env.DB.prepare("SELECT data FROM studio_frames WHERE id=? AND until>?").bind(id,now).first()}catch{}
 if(!row)return none();
 const picture=bytesOf(row.data);
 return new Response(request.method==="HEAD"?null:picture,{headers:{"Content-Type":"image/jpeg","Content-Length":String(picture.length),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
}
async function talk(url,key,init,fetcher){
 const r=await fetcher(url,{...init,redirect:"manual",headers:{Authorization:"Bearer "+key,...(init.body?{"Content-Type":"application/json"}:{})},signal:AbortSignal.timeout(60000)}),text=await r.text();
 if(!r.ok){const e=failed("agnes_"+r.status,text,key),h=r.headers.get("Retry-After");const ms=h&&(/^\d+$/.test(h)?Number(h)*1000:Date.parse(h)-Date.now());if(Number.isFinite(ms)&&ms>0)e.retryAfterMs=ms;throw e;}
 try{return JSON.parse(text)}catch{throw failed("agnes_answer",text,key)}
}
// Leaves one scene to be made and returns its number. The clip has the shape of the drawing: a shape asked for here is refused. "last" is the drawing to end on, if there is one.
export async function askClip({key,first,last,prompt,seconds=4,seed=1,now=Date.now(),fetcher=fetch}){
 const gate=autorizzaChiamata("agnes");if(!gate.ok)throw failed("agnes_audit_guard",gate.motivo);
 fetcher=fetchGuardato(fetcher);
 if(!key)throw failed("agnes_no_key");
 if(now>=FREE_READ)throw failed("agnes_price_unread","The free price was last read on 27 December 2026");
 const body={model:AGNES_MODEL,prompt,mode:"keyframe",first_frame:first,...(last?{last_frame:last}:{}),seconds:String(Math.max(4,Math.min(12,Math.ceil(seconds)))),size:"720P",seed,n:1};
 const x=await talk(AGNES_API+"/v1/videos",key,{method:"POST",body:JSON.stringify(body)},fetcher),id=x?.video_id??x?.id;
 if(typeof id!=="string"||!/^[\w.:=+/-]{4,400}$/.test(id))throw failed("agnes_no_id",JSON.stringify(x),key);
 return id;
}
// null while it is being made, the bytes of the MP4 when it is ready.
export async function readClip({key,id,fetcher=fetch}){
 const gate=autorizzaChiamata("agnes");if(!gate.ok)throw failed("agnes_audit_guard",gate.motivo);
 fetcher=fetchGuardato(fetcher);
 if(!key)throw failed("agnes_no_key");
 const x=await talk(AGNES_API+"/agnesapi?video_id="+encodeURIComponent(id)+"&model_name="+AGNES_MODEL,key,{method:"GET"},fetcher);
 if(x.status==="failed")throw failed("agnes_failed",JSON.stringify(x.error??x),key);
 if(x.status!=="completed")return null;
 let url;try{url=new URL(x.url)}catch{}if(url?.protocol!=="https:")throw failed("agnes_no_file",JSON.stringify(x),key);
 // The film may sit on another host: the key does not go there.
 const r=await fetcher(url.href,{signal:AbortSignal.timeout(60000)});if(!r.ok)throw failed("agnes_file_"+r.status);
 const film=new Uint8Array(await r.arrayBuffer());
 if(film.length<5000||film.length>30000000||new TextDecoder().decode(film.slice(4,8))!=="ftyp")throw failed("agnes_not_a_film");
 return film;
}
// Scenes waiting for their clip, one at a time in the service. The free queue is often full: the Worker asks again by itself, day and night, and a full
// queue is nobody's fault, so it does not count as a try.
const JOBS="CREATE TABLE IF NOT EXISTS studio_clip_jobs (episode INTEGER NOT NULL,name TEXT NOT NULL,data TEXT NOT NULL,prompt TEXT NOT NULL,seconds REAL NOT NULL,seed INTEGER NOT NULL,state TEXT NOT NULL,number TEXT,error TEXT,tries INTEGER NOT NULL DEFAULT 0,asked INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,PRIMARY KEY(episode,name))";
const TRIES=3,WAIT_MS=65000,MAKING_MS=45*60000,clipName=(episode,name)=>"clip:"+episode+":"+name;
export async function queueClip(db,{episode,name,data,prompt,seconds=4,seed=1},now=Date.now()){
 await db.prepare(JOBS).run();
 await db.prepare("INSERT OR REPLACE INTO studio_clip_jobs(episode,name,data,prompt,seconds,seed,state,next_at,created_at,updated_at) VALUES(?,?,?,?,?,?,'waiting',?,?,?)").bind(episode,name,data,prompt,seconds,seed,now,now,now).run();
}
// Autonomous episodes never replace a submitted job; duplicate cron deliveries keep its checkpoint.
export async function queueClipOnce(db,{episode,name,data,prompt,seconds=4,seed=1},now=Date.now()){
 await db.prepare(JOBS).run();
 const r=await db.prepare("INSERT OR IGNORE INTO studio_clip_jobs(episode,name,data,prompt,seconds,seed,state,next_at,created_at,updated_at) VALUES(?,?,?,?,?,?,'waiting',?,?,?)").bind(episode,name,data,prompt,seconds,seed,now,now,now).run();
 return r.meta?.changes===1;
}
export async function retireClip(db,episode,job,now=Date.now()){
 const r=await db.prepare("UPDATE studio_clip_jobs SET state='failed',data='',error='studio_motion_deadline',updated_at=? WHERE episode=? AND name=? AND state=? AND updated_at=? AND state IN ('waiting','making')").bind(now,episode,job.name,job.state,job.updated_at).run();
 return r.meta?.changes===1;
}
export async function clipJobs(db,episode){
 await db.prepare(JOBS).run();
 return (await db.prepare("SELECT name,state,number,error,tries,asked,seconds,seed,created_at,updated_at FROM studio_clip_jobs WHERE episode=? ORDER BY created_at,name").bind(episode).all()).results;
}
// Which service made each clip, and until when a service with a daily quota rests.
const RESTS="CREATE TABLE IF NOT EXISTS studio_service_rests (service TEXT PRIMARY KEY,until INTEGER NOT NULL,error TEXT)",HF="huggingface",LTX="huggingface-ltx",LTX_FAST="huggingface-ltx-fast",MOVING_MS=300000;
const first=(db,state,episode=null,due=null)=>db.prepare("SELECT * FROM studio_clip_jobs WHERE state=? AND NOT EXISTS(SELECT 1 FROM studio_episodes e WHERE e.id=studio_clip_jobs.episode AND e.stage='stopped') AND (? IS NULL OR episode=?) AND (? IS NULL OR next_at<=?) ORDER BY created_at,name LIMIT 1").bind(state,episode,episode,due,due).first();
// A scene is taken before a service is asked: two clocks that overlap never spend two turns on it. Null means that another one has it.
async function take(db,job,state,now,until){
 const r=await db.prepare("UPDATE studio_clip_jobs SET state=?,next_at=?,updated_at=? WHERE episode=? AND name=? AND state=? AND updated_at=? AND (? NOT IN (\'moving\',\'pixelster_moving\') OR NOT EXISTS(SELECT 1 FROM studio_clip_jobs WHERE state IN (\'moving\',\'pixelster_moving\'))) AND (?<>\'asking\' OR NOT EXISTS(SELECT 1 FROM studio_clip_jobs WHERE state IN (\'asking\',\'making\')))").bind(state,until,now,job.episode,job.name,job.state,job.updated_at,state,state).run();
 return r.meta?.changes===1?{...job,state,updated_at:now}:null;
}
const save=(db,job,state,now,x={})=>db.prepare("UPDATE studio_clip_jobs SET state=?,number=?,error=?,tries=?,asked=?,next_at=?,updated_at=? WHERE episode=? AND name=? AND updated_at=?")
 .bind(state,x.number??null,x.error??null,x.tries??job.tries,x.asked??job.asked,x.next??now+WAIT_MS-10000,now,job.episode,job.name,job.updated_at).run();
const wordsOf=e=>(e.message+" "+(e.says??"")).trim().slice(0,300);
const missed=async(db,job,now,e)=>{try{await db.prepare("DELETE FROM studio_clip_storage WHERE key=?").bind(clipName(job.episode,job.name)).run();}catch{}const tries=job.tries+1,error=wordsOf(e);await save(db,job,tries>=TRIES?"failed":"waiting",now,{error,tries,next:now+60000});return {did:"failed",error}};
// Room is found before a counted turn is spent, and before a finished clip is fetched.
async function room(env,job,now){const key=clipName(job.episode,job.name);await abandonClip(env,key).catch(()=>{});return reserveClipStorage(env,key,now)}
async function keep(env,job,film,now,number){
 const key=clipName(job.episode,job.name);if(film.byteLength>CLIP_BYTES)throw failed("clip_too_large");
 await storeClip(env,key,film);await save(env.DB,job,"ready",now,{number});
}
async function agnesTick(env,{now,fetcher,origin,episode}){
 const db=env.DB,http={key:env.AGNES_API_KEY,fetcher},found=await first(db,"making")??(episode===false?null:await first(db,"waiting",episode,now));
 if(!found||found.next_at>now)return {did:"nothing"};
 // "asking" keeps the other service away from the scene while this one answers.
 const job=await take(db,found,found.state==="waiting"?"asking":"making",now,now+WAIT_MS-10000);if(!job)return {did:"nothing"};
 try{
  if(job.state==="asking"){
   const picture=origin+await publishFrame(db,job.data,now),number=await askClip({...http,first:picture,prompt:job.prompt,seconds:job.seconds,seed:job.seed+job.tries,now});
   await save(db,job,"making",now,{number,asked:now});return {did:"asked",name:job.name};
  }
  const film=await readClip({...http,id:job.number});
  if(film){
   // A finished clip waits for its room: it is not made again.
   if(!await room(env,job,now)){await save(db,job,"making",now,{number:job.number,asked:now,error:"no room for the clip",next:now+1800000});return {did:"no_room"}}
   await keep(env,job,film,now,"agnes "+job.number);return {did:"ready",name:job.name};
  }
  if(now-job.asked>MAKING_MS)throw failed("agnes_too_long");
  await save(db,job,"making",now,{number:job.number});return {did:"making",name:job.name};
 }catch(e){
  const error=wordsOf(e);
  // No credit, no right or a price to read again: Agnes AI is not asked again for a day, and the scenes stay for the other service.
  if(/^agnes_(40[123]|price_unread)$/.test(e.message)){await rest(db,"agnes",now+86400000,error);await save(db,job,job.state==="making"?"making":"waiting",now,{number:job.state==="making"?job.number:null,error,next:now});return {did:"stopped",error}}
  // Only an explicit refusal permits a retry. The vendor cooldown must not delay a scene on another free route.
  if(e.message==="agnes_429"||e.message==="agnes_503"&&/"code"\s*:\s*"video_queue_full"/.test(e.says??"")||job.state==="making"&&(/^agnes_(5\d\d|file_(429|5\d\d))$/.test(e.message)||e.name==="TimeoutError"||e.name==="TypeError")){
   const delay=Math.max(e.message==="agnes_429"?900000:60000,e.retryAfterMs||0);
   await rest(db,"agnes",now+delay,error);
   await save(db,job,job.state==="asking"?"waiting":job.state,now,{number:job.number,error,next:now+(job.state==="asking"?60000:delay)});
   return {did:"full",error};
  }
  // An ambiguous POST cannot safely be repeated; use the local fallback, rather than request a second clip.
  if(job.state==="asking"&&(e.name==="TimeoutError"||e.name==="TypeError"||/^agnes_(answer|no_id|5\d\d)$/.test(e.message))){await save(db,job,"failed",now,{error:"agnes_submission_uncertain"});return {did:"failed",error:"agnes_submission_uncertain"}}
  return missed(db,job,now,e);
 }
}
const rest=(db,service,until,error)=>db.prepare("INSERT INTO studio_service_rests VALUES(?,?,?) ON CONFLICT(service) DO UPDATE SET until=MAX(until,excluded.until),error=excluded.error").bind(service,until,String(error).slice(0,300)).run();
const resting=async(db,service,now)=>!!await db.prepare("SELECT 1 ok FROM studio_service_rests WHERE service=? AND until>?").bind(service,now).first();
// Hugging Face gives eight turns a day: its own counter is read before a turn is spent, and until they come back it is left alone.
async function hfTick(env,{now,fetcher,episode,route=HF}){
 const db=env.DB,http={token:env.HF_TOKEN,fetcher};if(await resting(db,HF,now)||route!==HF&&await resting(db,route,now))return {did:"nothing"};
 const found=episode===false?null:await first(db,"waiting",episode,now);if(!found)return {did:"nothing"};
 let quota;try{quota=await readQuota(http)}catch(e){const delay=Math.max(60000,e.retryAfterMs??0,/_(?:401|402|403)$/.test(e.message)?86400000:0);await rest(db,HF,now+delay,wordsOf(e));return {did:"nothing"}}
 const empty=[quota.turns,quota.seconds].filter(x=>x.left===0);
 if(!empty.length&&!hfMotionBudget(quota)){await rest(db,HF,Math.max(now+60000,Date.parse(quota.turns.back)||0,Date.parse(quota.seconds.back)||0),"95% free quota ceiling or unverified counters");return {did:"nothing"}}
 if(empty.length){await rest(db,HF,Math.max(now+60000,...empty.map(q=>Date.parse(q.back)||now+3600000)),"daily quota used");return {did:"nothing"}}
 const lease=route===LTX?HF_LTX_SECONDS:route===LTX_FAST?HF_LTX_FAST_SECONDS:90;
 if(route!==HF&&(hfQuotaAvailable(quota)?.seconds??0)<lease)return {did:"quota_wait"};
 let job=await take(db,found,"moving",now,now+MOVING_MS);
 // The other provider may have claimed this scene while the free quota was read.
 if(!job){const another=await first(db,"waiting",episode,now);if(another)job=await take(db,another,"moving",now,now+MOVING_MS)}
 if(!job)return {did:"nothing"};
 if(!await room(env,job,now)){await rest(db,HF,now+1800000,"no room for the clip");await save(db,job,"waiting",now,{error:"no room for the clip",next:now});return {did:"no_room"}}
 try{await keep(env,job,await (route===LTX?moveLtxScene:route===LTX_FAST?moveLtxFastScene:moveScene)({...http,picture:job.data,prompt:job.prompt,seconds:job.seconds,seed:job.seed+job.tries,...(route!==HF||env.AION_ZEROGPU_ADMISSION==="true"?{admit:zeroGPUAdmission({db,token:env.HF_TOKEN,seconds:lease,fetcher:http.fetcher})}:{})}),now,route);return {did:"ready",name:job.name}}
 catch(e){if(e.message==="hf_admission_denied"){await save(db,job,"waiting",now,{error:e.message,next:now+60000});return {did:"quota_wait"}}const wait=quotaRest(e.says);if(!wait){if(route!==HF)await rest(db,route,now+60000,wordsOf(e));return missed(db,job,now,e)};await rest(db,HF,now+wait,wordsOf(e));await save(db,job,"waiting",now,{error:wordsOf(e),next:now});return {did:"rest"}}
}
async function pixelsterTick(env,{now,fetcher,episode}){
 const db=env.DB,found=episode===false?null:await first(db,"waiting",episode,now);
 if(!found)return {did:"nothing"};
 const job=await take(db,found,"pixelster_moving",now,now+MOVING_MS);
 if(!job)return {did:"nothing"};
 if(!await room(env,job,now)){await save(db,job,"waiting",now,{error:"no room for the clip",next:now+60000});return {did:"no_room"}}
 const result=await pixelsterVideo(env,job.data,job.prompt,job.seconds,{fetcher,clock:()=>now});
 if(result.state==="verified"){await keep(env,job,result.film,now,"pixelster");return {did:"ready",name:job.name}}
 await abandonClip(env,clipName(job.episode,job.name)).catch(()=>{});
 // Explicit refusal or failure on a free endpoint can rotate the scene without replaying on the same invocation.
 // Keep the same scene eligible for another provider; PixelSter has its own cooldown.
 await save(db,job,"waiting",now,{error:result.error,next:now+60000});return {did:"failed",error:result.error};
}
// Direct image + prompt video first. Keep a successful route sticky; rotate only when it fails or cannot be admitted.
// What is ready stays, so the work goes on from where it stopped.
export async function clipTick(env,{now=Date.now(),fetcher=fetch,origin="https://aion-control.mikistassi97.workers.dev",clock=Date.now}={}){
 fetcher=fetchGuardato(fetcher);
 const started=clock();
 const db=env.DB;if(env.AION_PAUSED==="true"||env.AION_STUDIO==="false"||!env.VIDEO)return {did:"nothing"};
 try{if(!await db.prepare("SELECT 1 ok FROM studio_clip_jobs WHERE state IN ('making','waiting','asking','moving','pixelster_moving') LIMIT 1").first())return {did:"nothing"}}catch{return {did:"nothing"}}
 const focus=await productionFocus(db),episode=focus?(focus.episode!=null&&["draw","move","ready","render"].includes(focus.stage)?focus.episode:false):null;
 await db.prepare(RESTS).run();
 // A cut-off local motion can resume; an unacknowledged remote submission must not be sent twice.
 await db.prepare("UPDATE studio_clip_jobs SET state=CASE WHEN state IN ('asking','pixelster_moving') THEN 'failed' ELSE 'waiting' END,error=CASE WHEN state='asking' THEN 'agnes_submission_uncertain' WHEN state='pixelster_moving' THEN 'pixelster_submission_uncertain' ELSE error END,updated_at=? WHERE state IN ('moving','asking','pixelster_moving') AND next_at<=?").bind(now,now).run();
 let diagnostic=false;
 try{diagnostic=!!await db.prepare("SELECT 1 FROM studio_media_checks WHERE capability='agnes_video' AND state IN ('running','pending') AND started_at>?").bind(now-2*3600000).first()}catch{}
 const agnes=env.AGNES_API_KEY&&guardCommerciale("agnes").ok&&!diagnostic&&!await resting(db,"agnes",now);
 // Production dispatch is sequential even when legacy parallel configuration is present.
 // Existing remote jobs must be polled independently of new dispatch.
 const pending=await db.prepare("SELECT 1 ok FROM studio_clip_jobs WHERE state='making' AND NOT EXISTS(SELECT 1 FROM studio_episodes e WHERE e.id=studio_clip_jobs.episode AND e.stage='stopped') LIMIT 1").first();
 if(pending&&agnes){const poll=await agnesTick(env,{now,fetcher,origin,episode});if(["ready","asked"].includes(poll.did))return poll;if(!env.HF_TOKEN&&!await pixelsterVideoReady(env))return poll;}
 await db.prepare("CREATE TABLE IF NOT EXISTS studio_motion_circle(id INTEGER PRIMARY KEY,state TEXT NOT NULL)").run();
 const row=await db.prepare("SELECT state FROM studio_motion_circle WHERE id=1").first();
 let state=row?JSON.parse(row.state):{};
 let shortBody=null;
 if(Number.isInteger(episode)){
  const current=await db.prepare("SELECT body FROM studio_episodes WHERE id=?").bind(episode).first();
  const body=current?JSON.parse(current.body):null;
  if(shortFormat(body?.production_profile))shortBody=body;
 }
 if(shortBody&&state.comboEpisode!==episode)state={...state,last:null,visited:[],comboEpisode:episode,combo:null};
 // Change preference once, without shortening an already scheduled retry.
 if(state.policy!=="direct-i2v-v2")state={policy:"direct-i2v-v2",nextAt:state.nextAt??0};
 const pixelster=guardCommerciale("pixelster").ok&&await pixelsterVideoReady(env)&&(await pixelsterAvailability(db,now)).reason==="available";
 const hfReady=!!env.HF_TOKEN&&!await resting(db,HF,now);
 const providers=[{id:HF,eligible:hfReady},{id:"pixelster",eligible:pixelster},{id:"agnes",eligible:!!agnes&&!pending&&now<FREE_READ},{id:LTX,eligible:hfReady&&env.AION_HF_LTX!=="false"&&!await resting(db,LTX,now)},{id:LTX_FAST,eligible:hfReady&&env.AION_HF_LTX!=="false"&&!await resting(db,LTX_FAST,now)}];
 for(let attempt=0;attempt<providers.length;attempt++){
 const combo=shortBody?shortComboChoice({stage:"motion",eligible:providers.filter(p=>p.eligible).map(p=>p.id),preferred:state.combo??shortBody.short_combo?.id,state,now}):null;
 const circleProviders=providers.map(p=>({...p,eligible:p.eligible&&!(state.visited??[]).includes(p.id)}));
 // Alternatives share the same GPU account, not independent capacity. After a
 // different provider fails, try the cheaper Wan route before its siblings.
 const preferWan=state.failed&&(!(state.visited??[]).length||["agnes","pixelster"].includes(state.last))&&circleProviders.find(p=>p.id===HF)?.eligible&&now>=(state.nextAt??0);
 const id=combo?.provider??(preferWan?HF:selectCircularProvider(circleProviders,state,now));
 if(!id){if(now>=(state.nextAt??0)){await db.prepare("INSERT OR REPLACE INTO studio_motion_circle(id,state) VALUES(1,?)").bind(JSON.stringify({...state,visited:[],nextAt:nextCircleAt(now)})).run();}return {did:"nothing",wait:60000};}
 const result=id==="agnes"?await agnesTick(env,{now,fetcher,origin,episode}):id==="pixelster"?await pixelsterTick(env,{now,fetcher,episode}):await hfTick(env,{now,fetcher,episode,route:id});
 const ok=["asked","ready","making"].includes(result.did);
 const completedAt=now+Math.max(0,clock()-started);
 state={policy:"direct-i2v-v2",...completeCircularProvider(id,ok?"success":"failure",completedAt),...(shortBody?{comboEpisode:episode,combo:combo?.combo??null,comboMode:combo?.mode??"circle",comboProvider:id}:{}),position:providers.findIndex(p=>p.id===id)+1,total:providers.length,visited:ok?[]:[...new Set([...(state.visited??[]),id])]};
 if(!ok&&providers.every(p=>!p.eligible||state.visited.includes(p.id))){state.nextAt=nextCircleAt(completedAt);state.visited=[];}
 await db.prepare("INSERT OR REPLACE INTO studio_motion_circle(id,state) VALUES(1,?)").bind(JSON.stringify(state)).run();
 if(ok||state.nextAt>now)return result;
 }
 return {did:"nothing",wait:60000};
}
