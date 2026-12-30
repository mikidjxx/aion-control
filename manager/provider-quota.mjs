import {productionBlock} from "./provider-contracts.mjs";
import {isScout,scoutKey,scoutProviders} from "./scout-providers.mjs";
import {isResearchService,researchKey,researchServices} from "./research-services.mjs";
import {quotaState,account} from "./accounting.mjs";
import {estimateEdgeRequest} from "./edge-provider.mjs";
// Media capabilities have their own proof: a failed chat model must not disable
// a verified image/VLM model. Keep the same account quota and provider rests.
const MEDIA_PROOF=Object.freeze({
 freeai:{id:"freeai_image",model:"sdxl"},
 talos:{id:"talos_vision",model:"llama-3.2-11b-vision:free"}
});
// Explicit reviewed limits only; atomic reservations shared across runtimes.
export async function reserveProvider(env,provider,now=Date.now(),{diagnostic=false,keepDaily=0,drawing=false,tokenReserve=14000,neuronReserve=null,mediaCapability=null}={}){
 if(!Number.isSafeInteger(keepDaily)||keepDaily<0)return false;
 const name=provider.toLowerCase(),media=MEDIA_PROOF[name];
 if(mediaCapability!==null&&(!media||media.id!==mediaCapability||diagnostic||name==="freeai"&&!drawing))return false;
 if(!drawing&&!diagnostic&&isScout(name))keepDaily+=scoutProviders[name].drawings??0;
 // Validate bounded reservation sizes before consuming a daily request slot.
 if(["groq","dlnew","inferaft"].includes(name)){
  const reserve=name==="groq"&&tokenReserve===14000?7600:tokenReserve;
  if(!Number.isSafeInteger(reserve)||reserve<1||reserve>(name==="groq"?7600:14000))return false;
 }
 if(name==="cloudflare"&&neuronReserve!==null&&(!Number.isSafeInteger(neuronReserve)||neuronReserve<1||neuronReserve>7000))return false;
 const prefix="AION_"+name.toUpperCase();
 const db=env.AION_DB||env.DB;
 if(!db||env.AION_PAUSED==="true"||productionBlock(name))return false;
 const registry=env.AION_D1_ROUTING==="yes";
 if(!registry&&(["groq","blockrun","dlnew","inferaft","tavily","firecrawl","lyrenth"].includes(name)||(name==="cloudflare"&&neuronReserve!==null)))return false;
 if(isScout(name)&&(!registry||!scoutKey(env,name)))return false;
 if(isResearchService(name)&&(!registry||!researchKey(env,name)))return false;
 if(name==="aisense"&&(!registry||!diagnostic))return false;
 const limits=registry?await quotaState(db,name,now):null;
 if(registry&&!limits?.eligible)return false;
 const ceiling=isScout(name)?scoutProviders[name]:isResearchService(name)?researchServices[name]:null;
 const daily=Math.min(Number(registry?limits.cap:env[prefix+"_DAILY_LIMIT"]),ceiling?.day??Infinity,registry?limits.used+limits.remaining:Infinity)-keepDaily, minute=Math.min(Number(registry?limits.minute_limit:env[prefix+"_MINUTE_LIMIT"]),ceiling?.minute??Infinity);
 if((!registry&&env[prefix+"_QUOTA_REVIEWED"]!=="yes")||!Number.isSafeInteger(daily)||daily<1||daily>100000||!Number.isSafeInteger(minute)||minute<1||(!registry&&minute>daily))return false;
 const day=new Date(now).toISOString().slice(0,10), slot=Math.floor(now/60000);
 if(!registry)await db.prepare("CREATE TABLE IF NOT EXISTS provider_quota (provider TEXT NOT NULL, day TEXT NOT NULL, used INTEGER NOT NULL, minute INTEGER NOT NULL, minute_used INTEGER NOT NULL, PRIMARY KEY(provider,day))").run();
 // Recheck the reviewed configuration and cooldown inside the reservation statement.
 // If an account observation changed between reads, defer until the next selection.
 const needsDiagnostic=(isScout(name)||isResearchService(name))&&!diagnostic&&!mediaCapability;
 const mediaGuard=mediaCapability?"EXISTS(SELECT 1 FROM studio_media_checks m WHERE m.capability=? AND m.model=? AND m.state='verified')":"1";
 const guard=registry?`SELECT ?,?,1,?,1 WHERE EXISTS(
 SELECT 1 FROM ai_infrastructure i JOIN ai_provider_limits l USING(provider)
 LEFT JOIN ai_provider_backoff f USING(provider) WHERE i.provider=? AND i.enabled=1 AND i.zero_cost_verified=1
 AND (?=1 OR i.status NOT IN ('diagnostic_pending','diagnostic_failed'))
 AND l.reviewed=1 AND length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0
 AND l.daily_limit>=? AND l.minute_limit>=? AND COALESCE(f.cooldown_until,0)<=?
 ) AND ${mediaGuard} AND ${needsDiagnostic?"EXISTS(SELECT 1 FROM ai_provider_diagnostics d WHERE d.provider=? AND d.status='verified' AND d.model=?)":"1"} AND (?<>'openrouter' OR EXISTS(SELECT 1 FROM ai_quota_observations o JOIN ai_observation_base b USING(provider)
 WHERE o.provider=? AND o.checked_at=? AND b.checked_at=o.checked_at AND b.local_used=? AND o.remaining=?))`:"VALUES(?,?,1,?,1)";
 const args=registry?[name,day,slot,name,Number(diagnostic||isScout(name)||isResearchService(name)),daily+keepDaily,minute,now,...(mediaCapability?[media.id,media.model]:[]),...(needsDiagnostic?[name,ceiling?.model??""]:[]),name,name,limits.checked_at??null,limits.local_used??null,limits.observed_remaining??null]:[name,day,slot];
 const r=await db.prepare("INSERT INTO provider_quota(provider,day,used,minute,minute_used) "+guard+" ON CONFLICT(provider,day) DO UPDATE SET used=used+1,minute=excluded.minute,minute_used=CASE WHEN minute=excluded.minute THEN minute_used+1 ELSE 1 END WHERE used<? AND (minute<excluded.minute OR (minute=excluded.minute AND minute_used<?))").bind(...args,daily,minute).run();
 if(r.meta?.changes!==1)return false;
 // Free.ai uses one daily token pool across text and images. Reserve conservatively before any dispatch.
 if(name==="freeai"){
  if(!registry)return false;
  const reserve=drawing?1000:Math.min(tokenReserve,10000);
  if(!Number.isSafeInteger(reserve)||reserve<1)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_freeai_token_reservations (day TEXT PRIMARY KEY, used INTEGER NOT NULL)").run();
  const tokens=await db.prepare("INSERT INTO ai_freeai_token_reservations(day,used) SELECT ?,COALESCE((SELECT tokens FROM ai_daily_usage WHERE provider='freeai' AND day=?),0)+? WHERE COALESCE((SELECT tokens FROM ai_daily_usage WHERE provider='freeai' AND day=?),0)+?<=27000 ON CONFLICT(day) DO UPDATE SET used=MAX(used,excluded.used-?)+? WHERE MAX(used,excluded.used-?)+?<=27000").bind(day,day,reserve,day,reserve,reserve,reserve,reserve,reserve).run();
  if(tokens.meta?.changes!==1)return false;
 }
 // Conservative rolling-hour reservation for BlockRun after daily admission.
 // Failed secondary reservations may consume a local daily slot, never a paid call.
 if(name==="blockrun"){
  if(!registry)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_hourly_reservations (provider TEXT NOT NULL, minute INTEGER NOT NULL, used INTEGER NOT NULL, PRIMARY KEY(provider,minute))").run();
  const hourly=await db.prepare("INSERT INTO ai_hourly_reservations(provider,minute,used) SELECT ?,?,1 WHERE (SELECT COALESCE(SUM(used),0) FROM ai_hourly_reservations WHERE provider=? AND minute>=?)<95 ON CONFLICT(provider,minute) DO UPDATE SET used=used+1").bind(name,slot,name,slot-60).run();
  if(hourly.meta?.changes!==1)return false;
 }
 // Monthly request/credit reservations for fixed one-credit research adapters.
 // Keep existing daily ceilings until account-wide balances and all call paths are verified.
 const monthlyCap={tavily:950,firecrawl:950,lyrenth:1900,browserbase_search:950,browserbase_fetch:950}[name];
 if(monthlyCap){
  if(!registry)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_monthly_reservations (provider TEXT NOT NULL, month TEXT NOT NULL, used INTEGER NOT NULL, PRIMARY KEY(provider,month))").run();
  const monthly=await db.prepare("INSERT INTO ai_monthly_reservations(provider,month,used) VALUES(?,?,1) ON CONFLICT(provider,month) DO UPDATE SET used=used+1 WHERE used<?").bind(name,day.slice(0,7),monthlyCap).run();
  if(monthly.meta?.changes!==1)return false;
 }
 // DLNew: conservative uncached weekly token budget. Charge the full bounded
 // input bytes plus output allowance and overhead, even on failed requests.
 if(name==="dlnew"){
  if(!registry)return false;
  const monday=new Date(now);monday.setUTCDate(monday.getUTCDate()-((monday.getUTCDay()+6)%7));
  const week=monday.toISOString().slice(0,10),reserve=tokenReserve;
  if(!Number.isSafeInteger(reserve)||reserve<1||reserve>14000)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_weekly_token_reservations (provider TEXT NOT NULL, week TEXT NOT NULL, used INTEGER NOT NULL, PRIMARY KEY(provider,week))").run();
  const weekly=await db.prepare("INSERT INTO ai_weekly_token_reservations(provider,week,used) VALUES(?,?,?) ON CONFLICT(provider,week) DO UPDATE SET used=used+excluded.used WHERE used+excluded.used<=?").bind(name,week,reserve,608000).run();
  if(weekly.meta?.changes!==1)return false;
 }
 // Shared conservative Groq budget, across all models on the same account.
 if(name==="groq"){
  if(!registry)return false;
  const reserve=tokenReserve===14000?7600:tokenReserve;
  if(!Number.isSafeInteger(reserve)||reserve<1||reserve>7600)return false;
  // Keep the existing 180k daily contract until the new accounting is tested.
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_groq_daily_reservations (day TEXT PRIMARY KEY, used INTEGER NOT NULL)").run();
  const dailyTokens=await db.prepare("INSERT INTO ai_groq_daily_reservations(day,used) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET used=used+excluded.used WHERE used+excluded.used<=180000").bind(day,reserve).run();
  if(dailyTokens.meta?.changes!==1)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_groq_token_reservations (minute INTEGER PRIMARY KEY, used INTEGER NOT NULL)").run();
  const tokens=await db.prepare("INSERT INTO ai_groq_token_reservations(minute,used) SELECT ?,? WHERE (SELECT COALESCE(SUM(used),0) FROM ai_groq_token_reservations WHERE minute>=?)+?<=7600 ON CONFLICT(minute) DO UPDATE SET used=used+excluded.used").bind(slot,reserve,slot-1,reserve).run();
  if(tokens.meta?.changes!==1)return false;
 }
 // Additional local Inferaft daily token reservation. Keep the existing
 // contract and account restrictions; do not assume promotional capacity.
 if(name==="inferaft"){
  if(!registry)return false;
  const reserve=tokenReserve;
  if(!Number.isSafeInteger(reserve)||reserve<1||reserve>14000)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_inferaft_token_reservations (day TEXT PRIMARY KEY, used INTEGER NOT NULL)").run();
  const tokens=await db.prepare("INSERT INTO ai_inferaft_token_reservations(day,used) VALUES(?,?) ON CONFLICT(day) DO UPDATE SET used=used+excluded.used WHERE used+excluded.used<=4500000").bind(day,reserve).run();
  if(tokens.meta?.changes!==1)return false;
  // Additional conservative rolling five-hour ceiling; not an account quota claim.
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_inferaft_window (minute INTEGER PRIMARY KEY, used INTEGER NOT NULL)").run();
  const window=await db.prepare("INSERT INTO ai_inferaft_window(minute,used) SELECT ?,? WHERE (SELECT COALESCE(SUM(used),0) FROM ai_inferaft_window WHERE minute>=?)+?<=3800000 ON CONFLICT(minute) DO UPDATE SET used=used+excluded.used").bind(slot,reserve,slot-300,reserve).run();
  if(window.meta?.changes!==1)return false;
 }
 // Local text reservation only; never overrides the paid-plan billing guard.
 if(name==="cloudflare"&&neuronReserve!==null){
  if(!registry||!Number.isSafeInteger(neuronReserve)||neuronReserve<1||neuronReserve>7000)return false;
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_cf_text_reservations (day TEXT PRIMARY KEY, used REAL NOT NULL)").run();
  const reserved=await db.prepare("INSERT INTO ai_cf_text_reservations(day,used) SELECT ?,COALESCE((SELECT neurons FROM ai_daily_usage WHERE provider='cloudflare' AND day=?),0)+? WHERE COALESCE((SELECT neurons FROM ai_daily_usage WHERE provider='cloudflare' AND day=?),0)+?<=7000 ON CONFLICT(day) DO UPDATE SET used=MAX(used,excluded.used-?)+? WHERE MAX(used,excluded.used-?)+?<=7000").bind(day,day,neuronReserve,day,neuronReserve,neuronReserve,neuronReserve,neuronReserve,neuronReserve).run();
  if(reserved.meta?.changes!==1)return false;
 }
 return true;
}
export function wrapProvider(env,p){
 return {...p,async complete(args){
  const prefix=p.id.split(":")[0],name=prefix==="edge"?"cloudflare":prefix;
  let options={};
  if(name==="cloudflare"){
   const estimate=estimateEdgeRequest(p.id.slice(p.id.indexOf(":")+1),args);
   if(estimate!==null)options={neuronReserve:estimate};
  }
  // Reject incompatible scout inputs before spending any reservation; preserve the full prompt for fallback.
  if(isScout(name)){
   if(typeof args.role!=="string"||typeof args.input!=="string")throw Error("invalid_response");
   const messages=[{role:"system",content:"Advisory text only. No external actions. "+args.role},{role:"user",content:args.input}];
   const bytes=new TextEncoder().encode(JSON.stringify(messages)).length;
   if(bytes>(name==="freeai"?8000:12000))throw Error("input_too_large");
   const output=Number.isSafeInteger(args.maxTokens)&&args.maxTokens>0?Math.min(args.maxTokens,1800):1000;
   if(name==="dlnew"||name==="freeai")options={tokenReserve:bytes+output+200};
  }
  if(name==="groq"){
   if(typeof args.role!=="string"||typeof args.input!=="string")throw Error("invalid_response");
   const messages=[{role:"system",content:"Advisory analysis only. No external actions. Role: "+args.role},{role:"user",content:args.input}];
   const output=Number.isSafeInteger(args.maxTokens)&&args.maxTokens>0?Math.min(args.maxTokens,1800):1000;
   options={tokenReserve:new TextEncoder().encode(JSON.stringify(messages)).length+output+200};
   if(options.tokenReserve>7600)throw Error("input_too_large");
  }
  if(name==="inferaft"){
   if(typeof args.role!=="string"||typeof args.input!=="string")throw Error("invalid_response");
   const messages=[{role:"system",content:"Advisory analysis only. No external actions. Role: "+args.role},{role:"user",content:args.input}];
   const output=Number.isSafeInteger(args.maxTokens)&&args.maxTokens>0?Math.min(args.maxTokens,1800):1000;
   options={tokenReserve:new TextEncoder().encode(JSON.stringify(messages)).length+output+200};
   if(options.tokenReserve>14000)throw Error("input_too_large");
  }
  if(!await reserveProvider(env,name,Date.now(),options))throw Error("Provider quota unavailable");
  if(name!=="inferaft")return account(env,name,measure=>p.complete({...args,measure}));
  const db=env.AION_DB||env.DB, lease=crypto.randomUUID();
  // Fail closed on orphaned leases: never expire a lease while a request
  // might still be running. Reconcile orphaned leases operationally.
  await db.prepare("CREATE TABLE IF NOT EXISTS ai_inferaft_leases (id TEXT PRIMARY KEY, created_at INTEGER NOT NULL)").run();
  const acquired=await db.prepare("INSERT INTO ai_inferaft_leases(id,created_at) SELECT ?,? WHERE (SELECT COUNT(*) FROM ai_inferaft_leases)<2").bind(lease,Date.now()).run();
  if(acquired.meta?.changes!==1)throw Error("Provider concurrency unavailable");
  try{return await account(env,name,measure=>p.complete({...args,measure}));}
  finally{await db.prepare("DELETE FROM ai_inferaft_leases WHERE id=?").bind(lease).run();}
 }};
}

