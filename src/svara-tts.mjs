import {retryAfterMs} from "../manager/provider-retry.mjs";
// Svara: documented prepaid free plan only. Never buy credits or fall back to a billable tier.
export const SVARA_MODEL="svara-tts-turbo",SVARA_LIMIT=95000;
const BASE="https://api.kenpathlabs.com/v1",MAX_BYTES=2_000_000;
const TABLE="CREATE TABLE IF NOT EXISTS studio_svara_budget (period TEXT PRIMARY KEY,reserved INTEGER NOT NULL,next_at INTEGER NOT NULL)";
const voices={en:"sv_a5thzx8v",it:"sv_bnaqa3fy"};
export const svaraConfigured=env=>!!env.DB&&typeof env.SVARA_API_KEY==="string"&&/^[^\s]{1,2048}$/.test(env.SVARA_API_KEY)&&(env.AION_SVARA_ZERO_SPEND==="confirmed"||env.AION_SVARA_ZERO_SPEND==null&&env.AION_SVARA_FREE_LOTS_ONLY==="true")&&env.AION_PAUSED!=="true"&&env.AION_STUDIO!=="false";
const int=n=>Number.isSafeInteger(n)&&n>=0;
export function freeSvaraUsage(x,now,chars){
 const period=new Date(now).toISOString().slice(0,7),month=x?.month,b=x?.balance;
 return x?.mode==="lots"&&x.plan?.id==="free"&&x.plan.monthly_characters===100000&&
  (x.subscription===null||(x.subscription?.plan_id==="free"&&x.subscription.auto_renew===false&&x.subscription.renewal_plan_id==null))&&
  month?.period===period&&Date.parse(month.resets_at)>now&&int(month.characters_used)&&month.characters_used+chars<=SVARA_LIMIT&&
  int(b?.characters_remaining)&&b.characters_remaining>=5000+chars&&int(b.total_granted)&&b.total_granted<=100000&&
  Array.isArray(b.lots)&&b.lots.length>0&&b.lots.every(l=>l.kind==="plan_grant"&&int(l.remaining)&&Date.parse(l.expires_at)>now)&&
  b.lots.reduce((sum,l)=>sum+l.remaining,0)===b.characters_remaining;
}
const error=e=>/^svara_http_[0-9]{3}$|^svara_(?:not_confirmed|quota_or_rate|unsafe_plan|invalid_audio|invalid_input|not_verified|preflight_transient)$/.test(e?.message??"")?e.message:"svara_request_failed";
export {error as svaraError};
async function request(fetcher,key,path,body,now){
 const r=await fetcher(BASE+path,{method:body?"POST":"GET",redirect:"error",signal:AbortSignal.timeout(25000),headers:{Authorization:"Bearer "+key,...(body?{"Content-Type":"application/json"}:{})},...(body?{body:JSON.stringify(body)}:{})});
 if(!r.ok)throw Object.assign(Error("svara_http_"+r.status),{status:r.status,retryAfterMs:retryAfterMs(r,now)});return r;
}
export async function svaraSpeech(env,input,lang,{fetcher=fetch,clock=Date.now,diagnostic=false}={}){
 if(!svaraConfigured(env))throw Error("svara_not_confirmed");
 if(typeof input!=="string"||!input.trim()||input.length>500||!voices[lang])throw Error("svara_invalid_input");
 const db=env.DB,now=clock(),period=new Date(now).toISOString().slice(0,7),chars=input.length;
 if(!diagnostic&&!await db.prepare("SELECT 1 FROM studio_media_checks WHERE capability='svara_tts' AND model=? AND state='verified'").bind(SVARA_MODEL).first())throw Error("svara_not_verified");
 await db.prepare(TABLE).run();
 // Reserve before any external request; failed/ambiguous attempts are never refunded. One attempt per minute.
 const slot=await db.prepare("INSERT INTO studio_svara_budget(period,reserved,next_at) VALUES(?,?,?) ON CONFLICT(period) DO UPDATE SET reserved=reserved+excluded.reserved,next_at=excluded.next_at WHERE reserved+excluded.reserved<=? AND next_at<=?").bind(period,chars,now+60000,SVARA_LIMIT,now).run();
 if(!slot.meta?.changes)throw Error("svara_quota_or_rate");
 let usage;
 try{usage=await (await request(fetcher,env.SVARA_API_KEY,"/usage",undefined,clock())).json()}
 catch(e){
  if(e.status===429||e.status>=500||!e.status){
   const delay=Math.max(e.status===429?7200000:60000,e.retryAfterMs||0);
   await db.prepare("UPDATE studio_svara_budget SET next_at=MAX(next_at,?) WHERE period=?").bind(clock()+delay,period).run();
   throw Error("svara_preflight_transient");
  }
  throw e;
 }
 if(!freeSvaraUsage(usage,clock(),chars))throw Error("svara_unsafe_plan");
 let r;
 try{r=await request(fetcher,env.SVARA_API_KEY,"/audio/speech",{input,voice:voices[lang],lang,response_format:"wav",sample_rate:24000,stream:false},clock())}
 catch(e){
  if(e.status===429||e.retryAfterMs)await db.prepare("UPDATE studio_svara_budget SET next_at=MAX(next_at,?) WHERE period=?").bind(clock()+Math.max(e.status===429?7200000:60000,e.retryAfterMs||0),period).run();
  throw e;
 }
 if(Number(r.headers.get("content-length"))>MAX_BYTES)throw Error("svara_invalid_audio");
 const reader=r.body?.getReader();if(!reader)throw Error("svara_invalid_audio");
 let size=0;const chunks=[];try{for(;;){const {value,done}=await reader.read();if(done)break;size+=value.length;if(size>MAX_BYTES)throw Error("svara_invalid_audio");chunks.push(value)}}finally{await reader.cancel().catch(()=>{})}
 const out=new Uint8Array(size);let offset=0;for(const chunk of chunks){out.set(chunk,offset);offset+=chunk.length}
 const ascii=(start,end)=>String.fromCharCode(...out.subarray(start,end));
 if(size<46||ascii(0,4)!=="RIFF"||ascii(8,12)!=="WAVE")throw Error("svara_invalid_audio");
 // Check PCM format and that non-empty data exists; reject truncated or silent responses.
 const view=new DataView(out.buffer);let pcm=false,spoken=false;
 for(let at=12;at+8<=size;){const n=view.getUint32(at+4,true),end=at+8+n;if(end>size)throw Error("svara_invalid_audio");
  if(ascii(at,at+4)==="fmt "&&n>=16)pcm=view.getUint16(at+8,true)===1&&view.getUint16(at+10,true)===1&&view.getUint32(at+12,true)===24000&&view.getUint16(at+22,true)===16;
  if(ascii(at,at+4)==="data"&&n>=4800&&n%2===0){for(let j=at+8;j+1<end;j+=2)if(Math.abs(view.getInt16(j,true))>8){spoken=true;break}}
  at=end+(n%2);
 }
 if(!pcm||!spoken)throw Error("svara_invalid_audio");
 return out;
}

