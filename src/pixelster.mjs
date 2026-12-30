import {MEDIA_HEALTH_SCHEMA,mediaCooldown,mediaFailure,mediaSuccess} from "./studio-provider-health.mjs";
import {CLIP_BYTES} from "./studio-kv-budget.mjs";
export const PIXELSTER_VIDEO_MODEL="PixelSter · Motion synthesis";
export const pixelsterEnabled=env=>!!env.DB&&env.AION_PIXELSTER_ENABLED==="true"&&env.AION_PAUSED!=="true"&&env.AION_STUDIO!=="false";
const PIXELSTER_BUDGET="CREATE TABLE IF NOT EXISTS studio_pixelster_budget(day TEXT PRIMARY KEY,used INTEGER NOT NULL,last_at INTEGER NOT NULL)";
const PIXELSTER_DAILY=6,PIXELSTER_INTERVAL=120000;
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
export async function reservePixelster(db,now){
 await db.prepare(PIXELSTER_BUDGET).run();
 if(await mediaCooldown(db,"pixelster")>now)return false;
 const day=new Date(now).toISOString().slice(0,10);
 const claim=await db.prepare("INSERT INTO studio_pixelster_budget(day,used,last_at) VALUES(?,1,?) ON CONFLICT(day) DO UPDATE SET used=used+1,last_at=excluded.last_at WHERE used<? AND last_at<=?").bind(day,now,PIXELSTER_DAILY,now-PIXELSTER_INTERVAL).run();
 return !!claim.meta?.changes;
}
export function pixelsterRest(response,now){
 const header=response.headers.get("Retry-After");const parsed=header&&(/^[0-9]+$/.test(header)?Number(header)*1000:Date.parse(header)-now);
 return Math.max(response.status===429||response.status===403?7200000:0,Number.isFinite(parsed)?parsed:0);
}

export const pixelsterVideoEnabled=env=>pixelsterEnabled(env)&&!!env.VIDEO;
export async function pixelsterVideoReady(env){
 if(!pixelsterVideoEnabled(env))return false;
 try{return !!await env.DB.prepare("SELECT 1 FROM studio_media_checks WHERE capability='pixelster_video' AND model=? AND state='verified'").bind(PIXELSTER_VIDEO_MODEL).first()}catch{return false}
}
export async function pixelsterVideo(env,picture,prompt,seconds,{fetcher=fetch,clock=Date.now}={}){
 if(!pixelsterVideoEnabled(env)||typeof picture!=="string"||picture.length>3500000*4/3||!/^[A-Za-z0-9+/]+={0,2}$/.test(picture)||typeof prompt!=="string"||!prompt.trim()||prompt.length>4000)return {state:"failed",error:"invalid_image"};
 const db=env.DB;
 await db.batch([db.prepare("CREATE TABLE IF NOT EXISTS studio_provider_cooldowns(provider TEXT PRIMARY KEY,until_at INTEGER NOT NULL)"),db.prepare(MEDIA_HEALTH_SCHEMA)]);
 if(!await reservePixelster(db,clock()))return {state:"deferred",error:"pixelster_quota_or_cooldown"};
 let rest=0;
 try{
  const header=atob(picture.slice(0,16)),mime=header.startsWith("\x89PNG\r\n\x1a\n")?"image/png":header.startsWith("\xff\xd8\xff")?"image/jpeg":header.startsWith("RIFF")&&header.slice(8,12)==="WEBP"?"image/webp":null;
  if(!mime)throw Error("invalid_image");
  const duration=Math.max(5,Math.min(20,Math.ceil(Number(seconds)||5)));
  const response=await fetcher("https://freeapi.pro/api/ptv",{method:"POST",redirect:"error",signal:AbortSignal.timeout(60000),headers:{"Content-Type":"application/json"},body:JSON.stringify({prompt,ratio:"9:16",duration,imageBase64:"data:"+mime+";base64,"+picture})});
  if(!response.ok){rest=pixelsterRest(response,clock());throw Error("HTTP "+response.status)}
  const data=await response.json();if(data.success!==true||typeof data.videoUrl!=="string")throw Error("invalid_response");
  let url;try{url=new URL(data.videoUrl)}catch{throw Error("unsafe_asset_url")}
  if(url.protocol!=="https:"||url.port||url.username||url.password||!(url.hostname==="freeapi.pro"||url.hostname.endsWith(".freeapi.pro")))throw Error("unsafe_asset_url");
  const media=await fetcher(url.href,{redirect:"error",signal:AbortSignal.timeout(30000)});
  if(!media.ok||Number(media.headers.get("content-length"))>CLIP_BYTES||!media.body)throw Error("invalid_video");
  const reader=media.body.getReader(),chunks=[];let size=0;
  try{for(;;){const {value,done}=await reader.read();if(done)break;size+=value.length;if(size>CLIP_BYTES)throw Error("invalid_video");chunks.push(value)}}finally{await reader.cancel().catch(()=>{})}
  const film=new Uint8Array(size);let offset=0;for(const chunk of chunks){film.set(chunk,offset);offset+=chunk.length}
  if(film.length<5000||String.fromCharCode(...film.slice(4,8))!=="ftyp")throw Error("invalid_video");
  await mediaSuccess(db,"pixelster");return {state:"verified",film};
 }catch(e){await mediaFailure(db,"pixelster",clock(),rest);return {state:"failed",error:/^(HTTP [0-9]{3}|invalid_image|invalid_video|invalid_response|unsafe_asset_url)$/.test(e?.message??"")?e.message:"media_request_failed"}}
}
