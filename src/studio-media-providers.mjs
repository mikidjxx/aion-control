import {PROVIDER_INTERVAL_MS} from "../manager/circular-provider-router.mjs";
import {providerHttpError} from "../manager/provider-retry.mjs";
import {MEDIA_HEALTH_SCHEMA,mediaCooldown,mediaFailure,mediaSuccess} from "./studio-provider-health.mjs";
import {AGNES_MODEL,FREE_READ,askClip,readClip,publishFrame} from "./agnes.mjs";
import {AGNES_TEST_FRAME} from "./agnes-diagnostic-frame.mjs";
import {SOGNI_MODEL,sogniEnabled,sogniImageStep} from "./sogni-image.mjs";
import {accountProbeAvailable,accountProbe,accountProbeError} from "./studio-account-preflight.mjs";
import {SVARA_MODEL,svaraConfigured,svaraSpeech,svaraError} from "./svara-tts.mjs";
import {scoutKey} from "../manager/scout-providers.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {account} from "../manager/accounting.mjs";
// Separate capability evidence: a successful text request does not verify a media model.
export const PIXELSTER_MODEL="PixelSter · Flux Dev";
export const pixelsterEnabled=env=>!!env.DB&&env.AION_PIXELSTER_ENABLED==="true"&&env.AION_PAUSED!=="true"&&env.AION_STUDIO!=="false";
export const MEDIA_CAPABILITIES=Object.freeze({
 pixelster_image:{provider:"pixelster",model:PIXELSTER_MODEL,kind:"image"},
 agnes_video:{provider:"agnes",model:AGNES_MODEL,kind:"image_to_video"},
 deepgram_account:{provider:"deepgram",model:"account-authentication",kind:"account_preflight"},
 assemblyai_account:{provider:"assemblyai",model:"account-authentication",kind:"account_preflight"},
 novita_account:{provider:"novita",model:"Kling · account balance",kind:"account_preflight"},
 replicate_account:{provider:"replicate",model:"MiniMax Video · account authentication",kind:"account_preflight"},
 freeai_image:{provider:"freeai",model:"sdxl",kind:"image"},
 talos_vision:{provider:"talos",model:"llama-3.2-11b-vision:free",kind:"vision"},
 modelscope_video:{provider:"modelscope",model:"Wan-AI/Wan2.2-T2V-A14B-BF16",kind:"text_to_video"},
 svara_account:{provider:"svara",model:"account-usage-lots",kind:"account_preflight"},
 svara_tts:{provider:"svara",model:SVARA_MODEL,kind:"speech"},
 sogni_account:{provider:"sogni",model:"account-balance-subscription",kind:"account_preflight"},
 sogni_image:{provider:"sogni",model:SOGNI_MODEL,kind:"image"},
 vercel_account:{provider:"vercel",model:"gateway-credit-balance",kind:"account_preflight"},
 kie_account:{provider:"kie",model:"Kling · starter credit balance",kind:"account_preflight"},
 wavespeed_account:{provider:"wavespeed",model:"Kling · starter credit balance",kind:"account_preflight"},
 piapi_account:{provider:"piapi",model:"Kling · starter credit balance",kind:"account_preflight"},
 tripo_account:{provider:"tripo",model:"Tripo API wallet · read-only",kind:"account_preflight"}
});
const TABLE="CREATE TABLE IF NOT EXISTS studio_media_checks (capability TEXT PRIMARY KEY, model TEXT NOT NULL, state TEXT NOT NULL, updated_at INTEGER NOT NULL, task TEXT, polls INTEGER NOT NULL DEFAULT 0, started_at INTEGER NOT NULL, error TEXT)";
const PIXELSTER_BUDGET="CREATE TABLE IF NOT EXISTS studio_pixelster_budget(day TEXT PRIMARY KEY,used INTEGER NOT NULL,last_at INTEGER NOT NULL)";
const PIXELSTER_DAILY=6,PIXELSTER_INTERVAL=120000;
const MAX_IMAGE=1000000,API="https://api-inference.modelscope.ai/v1/";
const red="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAIAAAAlC+aJAAAAb0lEQVR4nO3PAQkAAAyEwO9feoshgnABdLep8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3IPanc8OLDQitxAAAAAElFTkSuQmCC";
const ctx=(env,id)=>({db:env.DB,key:scoutKey(env,MEDIA_CAPABILITIES[id].provider),...MEDIA_CAPABILITIES[id]});
const active=(env,c)=>!!c.key&&!!c.db&&env.AION_PAUSED!=="true"&&env.AION_DIAGNOSTICS_ENABLED!=="false";
const errorCode=e=>/^(HTTP [0-9]{3}|asset_http_[0-9]{3}|invalid_image|invalid_video|invalid_response|unsafe_asset_url|asset_too_large|video_failed|video_expired)$/.test(e?.message??"")?e.message:"media_request_failed";
async function request(fetcher,url,key,method="GET",body,extra={}){
 const r=await fetcher(url,{method,redirect:"error",signal:AbortSignal.timeout(45000),headers:{Authorization:"Bearer "+key,...(body?{"Content-Type":"application/json"}:{}),...extra},...(body?{body:JSON.stringify(body)}:{})});
 if(!r.ok)throw providerHttpError(r,"HTTP ");
 return r.json();
}
function assetUrl(value,domains){
 let u;try{u=new URL(value)}catch{throw Error("unsafe_asset_url")}
 if(u.protocol!=="https:"||u.port||u.username||u.password||!domains.some(d=>u.hostname===d||u.hostname.endsWith("."+d)))throw Error("unsafe_asset_url");
 return u.toString();
}
async function assetBytes(fetcher,url,max,head=false){
 const r=await fetcher(url,{redirect:"error",signal:AbortSignal.timeout(20000),headers:head?{Range:"bytes=0-31"}:{}});
 if(!r.ok)throw Error("asset_http_"+r.status);
 if(!head&&Number(r.headers.get("content-length"))>max)throw Error("asset_too_large");
 const reader=r.body?.getReader();if(!reader)throw Error("invalid_response");
 let total=0;const chunks=[];
 try{
  while(true){const {value,done}=await reader.read();if(done)break;
   if(head){const part=value.subarray(0,max-total);chunks.push(part);total+=part.length;if(total>=max)break}
   else{total+=value.length;if(total>max)throw Error("asset_too_large");chunks.push(value)}
  }
 }finally{await reader.cancel().catch(()=>{})}
 const out=new Uint8Array(total);let at=0;for(const c of chunks){out.set(c,at);at+=c.length}return out;
}
const ascii=b=>String.fromCharCode(...b);
function image64(b){
 if(b.length<32||b.length>MAX_IMAGE||!(ascii(b.subarray(0,8))==="\x89PNG\r\n\x1a\n"||b[0]===255&&b[1]===216&&b[2]===255||ascii(b.subarray(0,4))==="RIFF"&&ascii(b.subarray(8,12))==="WEBP"))throw Error("invalid_image");
 let out="";for(let i=0;i<b.length;i+=8190)out+=btoa(ascii(b.subarray(i,i+8190)));return out;
}
// Free.ai states about 1,000 tokens for one SDXL picture and does not return a usage field.
const DRAW_TOKENS=1000;
async function draw(fetcher,key,prompt,measure){
 const result=await request(fetcher,"https://api.free.ai/v1/image/generate/",key,"POST",{model:MEDIA_CAPABILITIES.freeai_image.model,prompt,width:576,height:1024});
 measure?.({total_tokens:DRAW_TOKENS});
 const url=result.image_url??result.output_url??result.data?.[0]?.url;
 if(typeof url==="string"&&/^data:image\/(?:png|jpeg|webp);base64,/.test(url)){
  if(url.length>MAX_IMAGE*4/3+128)throw Error("asset_too_large");
  return image64(Uint8Array.from(atob(url.split(",")[1]),c=>c.charCodeAt(0)));
 }
 return image64(await assetBytes(fetcher,assetUrl(url,["free.ai"]),MAX_IMAGE));
}
// Public, credential-free API. AION's own conservative fair-use cap includes tests and ambiguous failures.
// Independent, read-only view of the local fair-use allowance, never a provider quota.
export async function pixelsterAvailability(db,now=Date.now()){
 const day=new Date(now).toISOString().slice(0,10),resetAt=Date.parse(day+"T00:00:00Z")+86400000;
 let row=null,cooldown=0;
 try{row=await db.prepare("SELECT used,last_at FROM studio_pixelster_budget WHERE day=?").bind(day).first()}catch(e){if(!/no such table/i.test(String(e?.message)))return {reason:"unknown"}}
 try{cooldown=await mediaCooldown(db,"pixelster")}catch(e){if(!/no such table/i.test(String(e?.message)))return {reason:"unknown"}}
 const used=Number(row?.used??0),remaining=Math.max(0,PIXELSTER_DAILY-used);
 if(!Number.isFinite(used)||used<0)return {reason:"unknown"};
 const localAt=remaining===0?resetAt:Math.max(now,Number(row?.last_at??0)+PIXELSTER_INTERVAL);
 const nextAt=Math.max(localAt,cooldown);
 return {limit:PIXELSTER_DAILY,used,remaining,resetAt,nextAt,reason:cooldown>now?"provider_cooldown":remaining===0?"daily_budget":localAt>now?"local_interval":"available"};
}
async function reservePixelster(db,now){
 await db.prepare(PIXELSTER_BUDGET).run();
 if(await mediaCooldown(db,"pixelster")>now)return false;
 const day=new Date(now).toISOString().slice(0,10);
 const claim=await db.prepare("INSERT INTO studio_pixelster_budget(day,used,last_at) VALUES(?,1,?) ON CONFLICT(day) DO UPDATE SET used=used+1,last_at=excluded.last_at WHERE used<? AND last_at<=?").bind(day,now,PIXELSTER_DAILY,now-PIXELSTER_INTERVAL).run();
 return !!claim.meta?.changes;
}
function pixelsterRest(response,now){
 const header=response.headers.get("Retry-After");const parsed=header&&(/^[0-9]+$/.test(header)?Number(header)*1000:Date.parse(header)-now);
 return Math.max(response.status===429||response.status===403?7200000:0,Number.isFinite(parsed)?parsed:0);
}
async function pixelsterImage(env,prompt,{fetcher,clock}){
 const db=env.DB;
 if(!await reservePixelster(db,clock()))return {state:"deferred",error:"pixelster_quota_or_cooldown"};
 let rest=0;
 try{
  const r=await fetcher("https://freeapi.pro/api/tti",{method:"POST",redirect:"error",signal:AbortSignal.timeout(25000),headers:{"Content-Type":"application/json"},body:JSON.stringify({prompt,ratio:"9:16"})});
  if(!r.ok){rest=pixelsterRest(r,clock());throw Error("HTTP "+r.status)}
  const data=await r.json();
  if(data.success!==true||typeof data.imageUrl!=="string")throw Error("invalid_response");
  const image=image64(await assetBytes(fetcher,assetUrl(data.imageUrl,["freeapi.pro"]),MAX_IMAGE));
  await mediaSuccess(db,"pixelster");return {state:"verified",image};
 }catch(e){
  await mediaFailure(db,"pixelster",clock(),rest);
  return {state:"failed",error:errorCode(e)};
 }
}
export async function drawPixelster(env,prompt,{fetcher=fetch,clock=Date.now}={}){
 if(!pixelsterEnabled(env)||typeof prompt!=="string"||!prompt.trim()||prompt.length>4000)return null;
 const db=env.DB;
 try{if(!await db.prepare("SELECT 1 FROM studio_media_checks WHERE capability='pixelster_image' AND model=? AND state='verified'").bind(PIXELSTER_MODEL).first())return null}catch{return null}
 const result=await pixelsterImage(env,prompt,{fetcher,clock});
 if(result.state==="failed")await db.prepare("UPDATE studio_media_checks SET error=?,updated_at=? WHERE capability='pixelster_image' AND state='verified'").bind(result.error,clock()).run();
 else if(result.state==="verified")await db.prepare("UPDATE studio_media_checks SET error=NULL,updated_at=? WHERE capability='pixelster_image' AND state='verified'").bind(clock()).run();
 return result.image??null;
}
async function vision(fetcher,key,role,input,measure){
 if(!Array.isArray(input)||input.length!==2||input[0]?.type!=="text"||input[1]?.type!=="image_url"||typeof input[0].text!=="string"||input[0].text.length>10000||!/^data:image\/(?:png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(input[1].image_url?.url??"")||input[1].image_url.url.length>1400000)throw Error("invalid_response");
 const r=await request(fetcher,"https://talosapi.com/v1/chat/completions",key,"POST",{model:MEDIA_CAPABILITIES.talos_vision.model,messages:[{role:"system",content:role},{role:"user",content:input}],max_tokens:900,stream:false});
 measure?.(r.usage);const answer=r.choices?.[0]?.message?.content;
 if(typeof answer!=="string"||!answer.trim())throw Error("invalid_response");return answer;
}
async function ready(env,id){
 const c=ctx(env,id);if(!active(env,c))return false;
 try{return !!await c.db.prepare("SELECT 1 FROM studio_media_checks WHERE capability=? AND model=? AND state='verified'").bind(id,c.model).first()}catch{return false}
}
export async function mediaSnapshot(db,env=null,now=Date.now()){
 let rows=[];try{rows=(await db.prepare("SELECT capability,model,state,updated_at,polls,error FROM studio_media_checks").all()).results}catch{}
 const pixelster=await pixelsterAvailability(db,now);
 return Object.entries(MEDIA_CAPABILITIES).map(([id,c])=>{
  const row=rows.find(r=>r.capability===id&&r.model===c.model);
  let state=row?.state??"untested",error=row?.error??null;
  if(env){
   const configured=c.kind==="account_preflight"?accountProbeAvailable(env,c.provider):id==="agnes_video"?!!env.AGNES_API_KEY:id==="svara_tts"?svaraConfigured(env):id==="sogni_image"?sogniEnabled(env):id==="pixelster_image"?pixelsterEnabled(env):!!scoutKey(env,c.provider);
   if(!configured){state="blocked";error=id==="svara_tts"&&env.SVARA_API_KEY?"svara_zero_spend_not_confirmed":id==="modelscope_video"?"modelscope_free_only_not_confirmed":"credential_or_free_guard_missing"}
  }
  return {id,...c,...row,state,error,...(id==="pixelster_image"?{availability:pixelster}:{}),production:!["text_to_video","account_preflight"].includes(c.kind)};
 });
}
// Only original, public background prompts, never character reference images. Existing QA still applies.
export async function drawFreeAI(env,prompt,{fetcher=fetch,clock=Date.now}={}){
 if(typeof prompt!=="string"||prompt.length>4000||!await ready(env,"freeai_image")||!await reserveProvider(env,"freeai",clock(),{drawing:true}))return null;
 try{return await account(env,"freeai",measure=>draw(fetcher,scoutKey(env,"freeai"),prompt,measure))}catch{return null}
}
export async function talosEyes(env,messages,parse,{fetcher=fetch,clock=Date.now}={}){
 if(!await ready(env,"talos_vision")||!await reserveProvider(env,"talos",clock()))return null;
 return {value:await account(env,"talos",async measure=>parse(await vision(fetcher,scoutKey(env,"talos"),messages.role,messages.input,measure))),engine:"talos"};
}
// One durable test per capability/model. Ambiguous submissions are not automatically repeated.
// Polls also reserve the ordinary provider's quota; there is no separate unmetered pipeline.
// Explicit 5xx failures on the free public image endpoint can recover quickly.
export function pixelsterDiagnosticDue(row,now,cooldown=0){
 if(cooldown>now)return false;
 if(!row||row.model!==PIXELSTER_MODEL)return true;
 if(row.state==="verified")return false;
 const retry=row.state==="deferred"||row.state==="failed"&&/^HTTP 5[0-9]{2}$/.test(row.error??"")?300000:7200000;
 return now-row.updated_at>=retry;
}
// A confirmed terminal Sogni workflow may be tested once more in the same UTC day.
 // Unknown submissions, funding/quote errors and paused jobs are never replayed early.
export function sogniTerminalRetry(row,now){
 return row?.model===SOGNI_MODEL&&row.state==="failed"&&row.error==="sogni_workflow_failed"&&
  now-row.updated_at>=7200000&&now-row.updated_at<86400000;
}
export async function runStudioMediaDiagnostic(env,{fetcher=fetch,clock=Date.now,imageOnly=false,imageBackground=true,imageEligible=null}={}){
 const db=env.DB;
 if(!db||env.AION_STUDIO==="false"||env.AION_PAUSED==="true"||env.AION_DIAGNOSTICS_ENABLED==="false"||!env.AGNES_API_KEY&&!svaraConfigured(env)&&!pixelsterEnabled(env)&&!Object.values(MEDIA_CAPABILITIES).some(c=>scoutKey(env,c.provider)||c.kind==="account_preflight"&&accountProbeAvailable(env,c.provider)))return {state:"disabled"};
 await db.prepare(TABLE).run();
 let lastImageResult=null;
 const history=new Map((await db.prepare("SELECT capability,updated_at FROM studio_media_checks").all()).results.map(r=>[r.capability,r.updated_at]));
 const order=["pixelster_image","sogni_image",...Object.keys(MEDIA_CAPABILITIES).filter(id=>!["sogni_image","pixelster_image"].includes(id))];
 order.sort((a,b)=>(history.get(a)??-1)-(history.get(b)??-1));
 for(const id of order){
  const capability=MEDIA_CAPABILITIES[id];
  if(imageOnly&&(capability.kind!=="image"||(imageEligible?!imageEligible.includes(id):!imageBackground&&id!=="pixelster_image")))continue;
  if(imageOnly&&lastImageResult&&(db.used?.queries??0)+20>=50)break;
  if(id==="pixelster_image"){
   if(!pixelsterEnabled(env))continue;
   const now=clock(),row=await db.prepare("SELECT * FROM studio_media_checks WHERE capability=?").bind(id).first();
   await db.batch([db.prepare("CREATE TABLE IF NOT EXISTS studio_provider_cooldowns(provider TEXT PRIMARY KEY,until_at INTEGER NOT NULL)"),db.prepare(MEDIA_HEALTH_SCHEMA)]);
   if(!pixelsterDiagnosticDue(row,now,await mediaCooldown(db,"pixelster")))continue;
   if((await pixelsterAvailability(db,now)).reason!=="available"){lastImageResult={id,state:"deferred",error:"pixelster_quota_or_cooldown"};continue;}
   // Compare the exact observed row; concurrent diagnostics cannot duplicate an image.
   const claim=await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,'running',?,?) ON CONFLICT(capability) DO UPDATE SET model=excluded.model,state='running',updated_at=excluded.updated_at,started_at=excluded.started_at,error=NULL WHERE model<>excluded.model OR (state<>'verified' AND state=? AND updated_at=?)").bind(id,PIXELSTER_MODEL,now,now,row?.state??"",row?.updated_at??-1).run();
   if(!claim.meta?.changes)continue;
   const result=await pixelsterImage(env,"Original colorful cartoon landscape, red paper kite floating over grassy hills, no people, no text.",{fetcher,clock});
   await db.prepare("UPDATE studio_media_checks SET state=?,error=?,updated_at=? WHERE capability=? AND state='running' AND started_at=?").bind(result.state,result.error??null,clock(),id,now).run();
   if(result.state==="deferred"){lastImageResult={id,state:result.state,error:result.error??null};continue;}
   if(imageOnly&&result.state!=="verified"&&result.state!=="pending"&&(imageBackground||imageEligible?.some(id=>id!=="pixelster_image"))&&(db.used?.queries??0)+20<50){lastImageResult={id,state:result.state,error:result.error??null};continue;}
   return {id,state:result.state,error:result.error??null};
  }
  if(id==="agnes_video"){
   if(!env.AGNES_API_KEY)continue;
   const now=clock(),row=await db.prepare("SELECT * FROM studio_media_checks WHERE capability=?").bind(id).first();
   // A successful production clip already constitutes provider evidence; don't waste another turn.
   if(!row||row.state==="failed"){
    let proven;try{proven=await db.prepare("SELECT 1 FROM studio_clip_jobs WHERE state='ready' AND number LIKE 'agnes %' AND updated_at>=? LIMIT 1").bind(row?.updated_at??0).first()}catch{}
    if(proven){await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,'verified',?,?) ON CONFLICT(capability) DO UPDATE SET state='verified',updated_at=excluded.updated_at,task=NULL,error=NULL WHERE state='failed' AND updated_at=?").bind(id,AGNES_MODEL,now,now,row?.updated_at??-1).run();continue}
   }
   if(row?.state==="running"&&now-row.started_at>300000){await db.prepare("UPDATE studio_media_checks SET state='failed',error='agnes_submission_uncertain',updated_at=? WHERE capability=? AND state='running' AND started_at=?").bind(now,id,row.started_at).run();continue}
   // A historic, task-less generic 503 gets one independent diagnostic after a full day.
   // New ambiguous submissions are never replayed; only explicit queue refusal is retryable.
   const poll=row?.state==="pending",retry=row?.state==="failed"&&!row.task&&row.model===AGNES_MODEL&&(
    ["agnes_429","agnes_queue_full"].includes(row.error)&&now-row.updated_at>=(row.error==="agnes_429"?300000:60000)||
    row.error==="agnes_503"&&row.polls===0&&now-row.updated_at>=86400000);
   let rest;try{rest=await db.prepare("SELECT until FROM studio_service_rests WHERE service='agnes' AND until>?").bind(now).first()}catch{}if(rest)continue;
   if(row&&!poll&&!retry||!poll&&now>=FREE_READ)continue;
   if(poll&&now-row.updated_at<60000)continue;
   if(poll&&(row.polls>=8||now-row.started_at>2*3600000)){
    await db.prepare("UPDATE studio_media_checks SET state='failed',error='agnes_test_expired',task=NULL,updated_at=? WHERE capability=? AND state='pending'").bind(now,id).run();continue;
   }
   // Do not compete for the same provider with an in-flight production scene.
   let busy;try{busy=await db.prepare("SELECT 1 FROM studio_clip_jobs WHERE state IN ('asking','making') LIMIT 1").first()}catch{}
   if(busy&&!poll)continue;
   const claim=poll?await db.prepare("UPDATE studio_media_checks SET updated_at=?,polls=polls+1 WHERE capability=? AND state='pending' AND updated_at=?").bind(now,id,row.updated_at).run():
    await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,'running',?,?) ON CONFLICT(capability) DO UPDATE SET state='running',updated_at=excluded.updated_at,started_at=excluded.started_at,polls=polls+1,error=NULL WHERE state='failed' AND model=excluded.model AND task IS NULL AND error=? AND polls=? AND updated_at=?").bind(id,AGNES_MODEL,now,now,row?.error??'',row?.polls??-1,row?.updated_at??-1).run();
   if(!claim.meta?.changes)continue;
   let state="failed",task=null,error=null;
   try{
    if(poll){
     const clip=await readClip({key:env.AGNES_API_KEY,id:row.task,fetcher});
     // readClip checks the MP4 signature and minimum file size; no diagnostic media is retained.
     state=clip?"verified":"pending";task=clip?null:row.task;
    }else{
     const path=await publishFrame(db,AGNES_TEST_FRAME,now);
     task=await askClip({key:env.AGNES_API_KEY,first:"https://aion-control.mikistassi97.workers.dev"+path,prompt:"Original cartoon: the red kite gently sways in the wind as its ribbon tail flutters. Fixed camera, preserve the drawing, no text.",seconds:4,now,fetcher});
     state="pending";
    }
   }catch(e){
    error=/^agnes_(?:[45][0-9]{2}|file_[45][0-9]{2}|not_a_film|failed|price_unread|no_file)$/.test(e?.message??"")?e.message:"agnes_submission_uncertain";
    if(!poll&&error==="agnes_503")error=/"code"\s*:\s*"video_queue_full"/.test(e.says??"")?"agnes_queue_full":"agnes_submission_uncertain";
    if((poll||["agnes_429","agnes_queue_full"].includes(error))&&e.retryAfterMs>0){
     await db.prepare("CREATE TABLE IF NOT EXISTS studio_service_rests(service TEXT PRIMARY KEY,until INTEGER NOT NULL,error TEXT)").run();
     await db.prepare("INSERT INTO studio_service_rests(service,until,error) VALUES('agnes',?,?) ON CONFLICT(service) DO UPDATE SET until=MAX(until,excluded.until),error=excluded.error").bind(clock()+e.retryAfterMs,error).run();
    }
    if(poll&&/^(agnes_(?:429|5[0-9]{2}|file_(?:429|5[0-9]{2}))|agnes_submission_uncertain)$/.test(error)){state="pending";task=row.task}
   }
   await db.prepare("UPDATE studio_media_checks SET state=?,task=?,error=?,updated_at=? WHERE capability=? AND updated_at=?").bind(state,task,error,clock(),id,now).run();
   return {id,state,error};
  }
  if(capability.kind==="account_preflight"){
   if(!accountProbeAvailable(env,capability.provider))continue;
   const now=clock(),claim=await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,'running',?,?) ON CONFLICT(capability) DO UPDATE SET state='running',updated_at=excluded.updated_at,started_at=excluded.started_at,error=NULL WHERE studio_media_checks.updated_at<=?").bind(id,capability.model,now,now,now-86400000).run();
   if(!claim.meta?.changes)continue;
   let state="account_checked",error;try{error=await accountProbe(env,capability.provider,fetcher)}catch(e){state="failed";error=accountProbeError(e)}
   await db.prepare("UPDATE studio_media_checks SET state=?,error=?,updated_at=? WHERE capability=? AND state='running' AND started_at=?").bind(state,error,clock(),id,now).run();
   return {id,state,error};
  }
  if(id==="sogni_image"){
   if(!sogniEnabled(env))continue;
   const now=clock(),row=await db.prepare("SELECT * FROM studio_media_checks WHERE capability=?").bind(id).first();
   if(row?.model===SOGNI_MODEL&&row.state==="verified")continue;
   if(row?.model===SOGNI_MODEL&&["pending","deferred"].includes(row.state)&&now-row.updated_at<PROVIDER_INTERVAL_MS)continue;
   const baseTask="diag-"+new Date(now).toISOString().slice(0,10);
   let task=(row?.state==="pending"||row?.state==="failed"&&row.error==="sogni_preflight_transient")&&row.task?row.task:baseTask;
   if(row?.model===SOGNI_MODEL&&row.state==="failed"&&row.error==="sogni_preflight_transient"&&now-row.updated_at<PROVIDER_INTERVAL_MS)continue;
   if(row?.model===SOGNI_MODEL&&row.state==="failed"&&row.error!=="sogni_preflight_transient"&&now-row.updated_at<86400000){
    if(!sogniTerminalRetry(row,now))continue;
    // The durable job must prove that the previous workflow actually reached failure.
    // Avoid creating a duplicate if the last submit was ambiguous or the extra test already ran.
    const previous=row.task??"diag-"+new Date(row.updated_at).toISOString().slice(0,10);
    try{
     const failed=await db.prepare("SELECT state,error FROM studio_sogni_jobs WHERE id=?").bind(previous).first();
     if(failed?.state!=="failed"||failed.error!=="sogni_workflow_failed")continue;
     task=baseTask+"-retry";
     if(await db.prepare("SELECT 1 FROM studio_sogni_jobs WHERE id=?").bind(task).first())continue;
    }catch{continue}
   }
   let result;try{result=await sogniImageStep(env,task,"Original flat cartoon background, a sunny green valley with distant mountains, no characters or lettering.",{fetcher,clock})}catch{result={state:"unavailable",error:"sogni_request_failed"}}
   const state=result.state==="ready"?"verified":result.state==="pending"?"pending":result.error==="sogni_busy"?"deferred":"failed",error=result.error??null;
   await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at,task,error) VALUES(?,?,?,?,?,?,?) ON CONFLICT(capability) DO UPDATE SET model=excluded.model,state=excluded.state,updated_at=excluded.updated_at,task=excluded.task,error=excluded.error").bind(id,SOGNI_MODEL,state,now,now,task,error).run();
   if(state==="deferred"||imageOnly&&state==="failed"){lastImageResult={id,state,error};continue;}
   return {id,state,error};
  }
  if(id==="svara_tts"){
   if(!svaraConfigured(env))continue;
   const now=clock(),claim=await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,\'running\',?,?) ON CONFLICT(capability) DO UPDATE SET state='running',updated_at=excluded.updated_at,started_at=excluded.started_at,error=NULL WHERE state='failed' AND error GLOB 'svara_http_5[0-9][0-9]' AND updated_at<=?").bind(id,SVARA_MODEL,now,now,now-PROVIDER_INTERVAL_MS).run();
   if(!claim.meta?.changes)continue;
   let state="verified",error=null;try{await svaraSpeech(env,"AION voice check.","en",{fetcher,clock,diagnostic:true})}catch(e){state="failed";error=svaraError(e)}
   await db.prepare("UPDATE studio_media_checks SET state=?,error=?,updated_at=? WHERE capability=? AND state=\'running\'").bind(state,error,clock(),id).run();return {id,state,error};
  }
  const c=ctx(env,id);if(!active(env,c))continue;
  const now=clock(),row=await db.prepare("SELECT * FROM studio_media_checks WHERE capability=?").bind(id).first();
  const poll=row?.model===c.model&&row.state==="pending";
  // Vision is a read-only analysis, so an explicit 5xx is also safe to retest.
  // Never automatically replay ambiguous image/video generation submissions.
  const retry=row?.model===c.model&&row.state==="failed"&&(row.error==="HTTP 429"||id==="talos_vision"&&/^(HTTP 5[0-9]{2}|invalid_response|media_request_failed)$/.test(row.error??""))&&now-row.updated_at>=(id==="talos_vision"?PROVIDER_INTERVAL_MS:2*3600000);
  if(row?.model===c.model&&!poll&&row.state!=="deferred"&&!retry)continue;
  if(poll&&now-row.updated_at<15*60000)continue;
  if(poll&&(row.polls>=3||now-row.started_at>24*3600000)){
   await db.prepare("UPDATE studio_media_checks SET state='failed',error='video_expired',task=NULL,updated_at=? WHERE capability=? AND state='pending'").bind(now,id).run();continue;
  }
  if(!await reserveProvider(env,c.provider,now,{keepDaily:id==="modelscope_video"&&!poll?1:0,drawing:id==="freeai_image"}))continue;
  const claim=poll?await db.prepare("UPDATE studio_media_checks SET updated_at=?,polls=polls+1 WHERE capability=? AND state='pending' AND updated_at=?").bind(now,id,row.updated_at).run():
   await db.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES(?,?,'running',?,?) ON CONFLICT(capability) DO UPDATE SET model=excluded.model,state='running',updated_at=excluded.updated_at,started_at=excluded.started_at,task=NULL,polls=0,error=NULL WHERE model<>excluded.model OR state='deferred' OR (state='failed' AND (error='HTTP 429' OR (capability='talos_vision' AND (error GLOB 'HTTP 5[0-9][0-9]' OR error IN ('invalid_response','media_request_failed')))) AND updated_at<=?)").bind(id,c.model,now,now,now-(id==="talos_vision"?PROVIDER_INTERVAL_MS:2*3600000)).run();
  if(!claim.meta?.changes)continue;
  let state="failed",task=null,error=null;
  try{
   await account(env,c.provider,async measure=>{
    if(id==="freeai_image"){await draw(fetcher,c.key,"Original abstract flat illustration: yellow sun above a purple mountain, no characters, no text.",measure);state="verified";return}
    if(id==="talos_vision"){
     const answer=await vision(fetcher,c.key,"Return only JSON.",[{type:"text",text:'What is the dominant color? Return an object with a single "color" property and its English color name.'},{type:"image_url",image_url:{url:red}}],measure);
     if(JSON.parse(answer.replace(/^\s*```(?:json)?\s*/i,"").replace(/\s*```\s*$/,"")).color?.toLowerCase()!=="red")throw Error("invalid_response");
     state="verified";return;
    }
    if(!poll){
     const x=await request(fetcher,API+"videos/generations",c.key,"POST",{model:c.model,prompt:"Original flat animation of a red paper kite drifting across a clear blue sky, visible motion, no people, no text.",size:"768x1280",duration:3,steps:20,guidance:7});
     if(!/^[A-Za-z0-9_-]{1,128}$/.test(x.task_id??""))throw Error("invalid_response");
     state="pending";task=x.task_id;return;
    }
    const x=await request(fetcher,API+"tasks/"+row.task,c.key,"GET",undefined,{"X-ModelScope-Task-Type":"video_generation"});
    const status=String(x.task_status??x.status??"").toUpperCase();
    if(status==="SUCCEED"){
     const b=await assetBytes(fetcher,assetUrl(x.outputs?.url,["modelscope.ai","modelscope.cn","aliyuncs.com","alicdn.com"]),32,true);
     if(ascii(b.subarray(4,8))!=="ftyp")throw Error("invalid_video");state="verified";
    }else if(["PENDING","RUNNING","QUEUED","PROCESSING"].includes(status)){state="pending";task=row.task}
    else throw Error("video_failed");
   });
  }catch(e){
   error=errorCode(e);
   // A status request costs no new video generation. Keep the existing task ID through network/rate failures.
   if(poll&&/^(HTTP (429|5[0-9]{2})|media_request_failed)$/.test(error)){state="pending";task=row.task}
   else{state="failed";task=null}
  }
  await db.prepare("UPDATE studio_media_checks SET state=?,task=?,error=?,updated_at=? WHERE capability=? AND updated_at=?").bind(state,task,error,clock(),id,now).run();
  return {id,state,error};
 }
 return lastImageResult??{state:"no_due_media"};
}

