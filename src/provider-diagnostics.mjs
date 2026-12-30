import {PROVIDER_INTERVAL_MS} from "../manager/circular-provider-router.mjs";
import {recoverRateLimitedEngines} from "../manager/rate-limit-recovery.mjs";
import {activateAttestedScouts} from "../manager/infrastructure-registry.mjs";
import {isScout} from "../manager/scout-providers.mjs";
import {isResearchService,researchDiagnosticProviders} from "../manager/research-services.mjs";
import {publicUUID} from "../manager/aisense-tools.mjs";
import {agentReviewProviders,configuredProviders} from "../manager/routes.mjs";
import {inventory,account} from "../manager/accounting.mjs";
import {reserveProvider,wrapProvider} from "../manager/provider-quota.mjs";

// A fixed, public arithmetic task. Never include wallet details or candidate data.
const question="Calcola 19 + 23. Rispondi con il solo oggetto JSON {\"answer\":numero}.";
export function verifyDiagnostic(raw){
 if(typeof raw!=="string"||raw.length>2048)return false;
 try{
  const result=JSON.parse(raw.trim().replace(/^\x60{3}(?:json)?\s*/i,"").replace(/\s*\x60{3}$/,""));
  return result!==null&&typeof result==="object"&&!Array.isArray(result)&&Object.keys(result).length===1&&result.answer===42;
 }catch{return false;}
}
// Filter completed or not-yet-due checks in memory, before spending D1 writes.
// The atomic SQL claim below remains authoritative for concurrent workers.
function diagnosticDue(row,model,now,day){
 if(!row.diagnostic_status||row.diagnostic_model!==model)return true;
 const state=row.diagnostic_status,age=now-Date.parse(row.diagnostic_attempted_at);
 if(state==="running")return age>=5*60000;
 if(state==="deferred"&&age>=PROVIDER_INTERVAL_MS)return true;
 if(state==="failed"&&/^(timeout$|invalid_response$|empty_response$|Provider unavailable: (5|429)|HTTP (5|429))/.test(row.diagnostic_error??"")&&age>=PROVIDER_INTERVAL_MS)return true;
 return state!=="verified"&&row.diagnostic_day<day;
}
export function dueDiagnostics(rows,providers,now){
 const day=new Date(now).toISOString().slice(0,10);
 const model=row=>providers.get(row.provider)?.id.slice(row.provider.length+1);
 const first=r=>!r.diagnostic_status||r.diagnostic_model!==model(r);
 const newlyAttested=r=>isScout(r.provider)||isResearchService(r.provider);
 return rows.filter(r=>r.eligible&&providers.has(r.provider)&&diagnosticDue(r,model(r),now,day))
  .sort((a,b)=>Number(first(b))-Number(first(a))||Number(newlyAttested(b))-Number(newlyAttested(a))||
   (Date.parse(a.diagnostic_attempted_at)||0)-(Date.parse(b.diagnostic_attempted_at)||0)||b.score-a.score||a.provider.localeCompare(b.provider))
  .map(r=>r.provider);
}
// A separate daily claim preserves the previous successful model diagnostic.
 // Only recover already proven text engines with recent failures and free capacity.
const recoveryFault=/^(timeout|invalid_response|empty_response|input_too_large|provider_error|rate_limit|temporary_error|http_429|http_5[0-9]{2})$/;
export function recoveryCandidates(rows,providers){
 return rows.filter(r=>{
  const p=providers.get(r.provider);
  return r.eligible&&r.infrastructure_type!=="service"&&r.provider!=="cloudflare"&&
   p?.enabled===true&&p.zeroCostVerified===true&&r.diagnostic_status==="verified"&&
   r.diagnostic_model===p.id.slice(r.provider.length+1)&&r.successful_calls>0&&
   !["diagnostic_pending","diagnostic_failed","billing_blocked"].includes(r.status)&&
   r.failed>=3&&(!r.ok||r.cooldown_until>0)&&recoveryFault.test(r.last_error??"");
 }).sort((a,b)=>Number(!b.ok)-Number(!a.ok)||b.failed-a.failed||a.provider.localeCompare(b.provider));
}
export function recoveryDue(row,now){
 if(!row)return true;
 const age=now-Date.parse(row.attempted_at);
 return (row.status==="running"&&age>=5*60000)||(row.status==="failed"&&age>=PROVIDER_INTERVAL_MS)||(row.status==="deferred"&&age>=PROVIDER_INTERVAL_MS);
}
async function recoverProvenEngine(env,rows,providers,now,timeoutMs){
 const candidates=recoveryCandidates(rows,providers);
 if(!candidates.length)return {status:"no_due_diagnostic"};
 const db=env.DB,day=new Date(now()).toISOString().slice(0,10);
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_provider_recovery_checks(provider TEXT NOT NULL,day TEXT NOT NULL,model TEXT NOT NULL,status TEXT NOT NULL,attempted_at TEXT NOT NULL,finished_at TEXT,error TEXT,PRIMARY KEY(provider,day))").run();
 const seen=new Map((await db.prepare("SELECT provider,status,attempted_at FROM ai_provider_recovery_checks WHERE day=?").bind(day).all()).results.map(r=>[r.provider,r]));
 for(const row of candidates){
  const name=row.provider;
  if(!recoveryDue(seen.get(name),now()))continue;
  const p=providers.get(name),model=p.id.slice(name.length+1),at=now(),stamp=new Date(at).toISOString();
  // Recheck active status and cooldown in the claim; the ordinary reservation
  // independently rechecks quota, account approval, model, and rate limits.
  const claim=await db.prepare(`INSERT INTO ai_provider_recovery_checks(provider,day,model,status,attempted_at)
   SELECT ?,?,?,'running',? WHERE EXISTS(SELECT 1 FROM ai_infrastructure i
   JOIN ai_provider_diagnostics d USING(provider) LEFT JOIN ai_provider_backoff b USING(provider)
   JOIN ai_daily_usage u ON u.provider=i.provider AND u.day=?
   WHERE i.provider=? AND i.enabled=1 AND i.zero_cost_verified=1 AND i.successful_calls>0
   AND i.status NOT IN ('diagnostic_pending','diagnostic_failed','billing_blocked')
   AND d.status='verified' AND d.model=? AND COALESCE(b.cooldown_until,0)<=?
   AND u.failed>=3 AND (u.ok=0 OR COALESCE(b.cooldown_until,0)>0) AND i.last_error=?)
   ON CONFLICT(provider,day) DO UPDATE SET model=excluded.model,status=\x27running\x27,attempted_at=excluded.attempted_at,finished_at=NULL,error=NULL
   WHERE (ai_provider_recovery_checks.status=\x27running\x27 AND julianday(ai_provider_recovery_checks.attempted_at)<=julianday(excluded.attempted_at,\x27-5 minutes\x27))
   OR (ai_provider_recovery_checks.status=\x27failed\x27 AND julianday(ai_provider_recovery_checks.attempted_at)<=julianday(excluded.attempted_at,\x27-2 hours\x27))
   OR (ai_provider_recovery_checks.status=\x27deferred\x27 AND julianday(ai_provider_recovery_checks.attempted_at)<=julianday(excluded.attempted_at,\x27-15 minutes\x27))`)
   .bind(name,day,model,stamp,day,name,model,at,row.last_error).run();
  if(!claim.meta?.changes)continue;
  let status="failed",error=null;
  try{
   // Validate inside accounting: an invalid answer cannot clear the failure streak.
   const checked=wrapProvider(env,{...p,async complete(args){
    const signal=AbortSignal.timeout(timeoutMs);
    let abort;
    const timeout=new Promise((_,reject)=>{abort=()=>reject(Error("timeout"));signal.addEventListener("abort",abort,{once:true})});
    try{
     const raw=await Promise.race([p.complete({...args,signal}),timeout]);
     if(!verifyDiagnostic(raw))throw Error("invalid_response");
     return raw;
    }finally{signal.removeEventListener("abort",abort)}
   }});
   await checked.complete({role:"Recovery check. Return only a JSON object.",input:question,maxTokens:400});
   status="verified";
  }catch(e){
   if(/^Provider (quota|concurrency) unavailable$/.test(e?.message??""))status="deferred";
   error=/^(HTTP [0-9]{3}|Provider unavailable: [0-9]{3}|timeout|invalid_response|empty_response|Provider (quota|concurrency) unavailable)$/.test(e?.message??"")?e.message:"provider_or_storage_error";
  }
  await db.prepare("UPDATE ai_provider_recovery_checks SET status=?,finished_at=?,error=? WHERE provider=? AND day=? AND status='running' AND attempted_at=?").bind(status,new Date(now()).toISOString(),error,name,day,stamp).run();
  return {provider:name,status,recovery:true,error};
 }
 return {status:"no_due_diagnostic"};
}
// Successful proof is retained. Retry safe transient failures after one minute,
// subject to provider-specific quota, cooldown and admission checks.
// A durable claim prevents two cron deliveries from sending the same test.
export async function runProviderDiagnostic(env,{fetcher=fetch,now=Date.now,timeoutMs=45000}={}){
 if(env.AION_D1_ROUTING!=="yes"||env.AION_PAUSED==="true"||env.AION_DIAGNOSTICS_ENABLED==="false")return {status:"disabled"};
 const db=env.DB;
 const configured=configuredProviders(env,fetcher);
 await activateAttestedScouts(env,configured);
 await recoverRateLimitedEngines(env,configured,now());
 const map=new Map(agentReviewProviders(env,"Crypto Work",fetcher).map(p=>[p.id.split(":")[0],p]));
 // Test the same configured model that the manager will actually use.
 for(const p of configured)map.set(p.id.split(":")[0],p);
 for(const p of researchDiagnosticProviders(env,fetcher))map.set(p.id.split(":")[0],p);
 map.set("aisense",{id:"aisense:uuid",complete:({signal})=>publicUUID({fetcher,signal})});
 const start=now(),day=new Date(start).toISOString().slice(0,10);
 const rows=await inventory(db,start);
 const names=dueDiagnostics(rows,map,start);
 // Bound the D1 work even when reservations are concurrently exhausted. Deferred
 // checks become due again; the next cron can reach the remaining candidates.
 for(const name of names.slice(0,3)){
  const provider=map.get(name);
  if(!provider)continue;
  const stamp=new Date(now()).toISOString(),model=provider.id.slice(name.length+1);
  const claimed=await db.prepare(`INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model)
   VALUES(?,?,'running',?,?) ON CONFLICT(provider) DO UPDATE SET day=excluded.day,status='running',
   attempted_at=excluded.attempted_at,model=excluded.model,finished_at=NULL,answer=NULL,error=NULL
   WHERE (ai_provider_diagnostics.status='deferred' AND julianday(ai_provider_diagnostics.attempted_at)<=julianday(excluded.attempted_at,'-1 minute')) OR ai_provider_diagnostics.model<>excluded.model OR
   (ai_provider_diagnostics.status='failed' AND (ai_provider_diagnostics.error IN ('timeout','invalid_response','empty_response') OR ai_provider_diagnostics.error LIKE 'Provider unavailable: 5%' OR ai_provider_diagnostics.error LIKE 'Provider unavailable: 429%' OR ai_provider_diagnostics.error LIKE 'HTTP 5%' OR ai_provider_diagnostics.error LIKE 'HTTP 429%')
   AND julianday(ai_provider_diagnostics.attempted_at)<=julianday(excluded.attempted_at,'-1 minute')) OR
   (ai_provider_diagnostics.status='running' AND julianday(ai_provider_diagnostics.attempted_at)<=julianday(excluded.attempted_at,'-5 minutes')) OR
   (ai_provider_diagnostics.status NOT IN ('verified','running') AND ai_provider_diagnostics.day<excluded.day)`)
   .bind(name,day,stamp,model).run();
  if(!claimed.meta.changes)continue;
  let status="deferred",answer=null,error=null;
  try{
   const diagnosticRole="Test diagnostico. Restituisci solo un oggetto JSON.";
   const tokenReserve=new TextEncoder().encode(JSON.stringify([{role:"system",content:"Advisory analysis only. No external actions. Role: "+diagnosticRole},{role:"user",content:question}])).length+1700;
   if(await reserveProvider(env,name,now(),{diagnostic:true,tokenReserve})){
    status="failed";
    await account(env,name,async measure=>{
     const signal=AbortSignal.timeout(timeoutMs);
     let abort;
     const timeout=new Promise((_,reject)=>{
      abort=()=>reject(Error("timeout"));signal.addEventListener("abort",abort,{once:true});
     });
     try{
      const raw=await Promise.race([provider.complete({role:diagnosticRole,input:question,maxTokens:1500,signal,measure}),timeout]);
      if(name!=="aisense"){if(!verifyDiagnostic(raw))throw Error("invalid_response");answer=42;}
     }finally{signal.removeEventListener("abort",abort);}
    });
    status="verified";
   }
  }catch(e){
   error=/^(HTTP [0-9]{3}|Provider unavailable: [0-9]{3}|timeout|invalid_response|empty_response)$/.test(e?.message)?e.message:"provider_or_storage_error";
   if(typeof e?.detail==="string"&&/^[a-z_]{1,30}$/.test(e.detail))error+=" ("+e.detail+")";
   // Reservation may have been committed even if storage failed, so do not retry today.
   status="failed";
   answer=null;
  }
  await db.prepare("UPDATE ai_provider_diagnostics SET status=?,finished_at=?,answer=?,error=? WHERE provider=? AND attempted_at=? AND status='running'")
   .bind(status,new Date(now()).toISOString(),answer,error,name,stamp).run();
  if(status!=="deferred")await db.prepare("UPDATE ai_infrastructure SET status=? WHERE provider=? AND enabled=1 AND status IN ('diagnostic_pending','diagnostic_failed')").bind(status==="verified"?"diagnostic_verified":"diagnostic_failed",name).run();
  if(status==="deferred")continue;
  return {provider:name,status,answer,error};
 }
 if(names.length>3)return {status:"diagnostic_queue_pending"};
 // A failed or deferred initial diagnostic already used this turn.
 if(names.length)return {status:"no_due_diagnostic"};
 return recoverProvenEngine(env,rows,map,now,timeoutMs);
}


