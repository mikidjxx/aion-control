import {recoverRateLimitedEngines} from "../manager/rate-limit-recovery.mjs";
import {activateAttestedScouts} from "../manager/infrastructure-registry.mjs";
import {isScout} from "../manager/scout-providers.mjs";
import {isResearchService,researchDiagnosticProviders} from "../manager/research-services.mjs";
import {publicUUID} from "../manager/aisense-tools.mjs";
import {agentReviewProviders,configuredProviders} from "../manager/routes.mjs";
import {inventory,account} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";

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
 if(state==="deferred"&&age>=15*60000)return true;
 if(state==="failed"&&/^(timeout$|Provider unavailable: (5|429)|HTTP (5|429))/.test(row.diagnostic_error??"")&&age>3*3600000)return true;
 return state!=="verified"&&row.diagnostic_day<day&&(state!=="running"||age>2*60000);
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
// Once per approved provider; failed or interrupted attempts may be retried on a later UTC day, and after three hours
// when the provider itself was unavailable (5xx, 429, timeout).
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
 const names=dueDiagnostics(await inventory(db,start),map,start);
 // Bound the D1 work even when reservations are concurrently exhausted. Deferred
 // checks become due again; the next cron can reach the remaining candidates.
 for(const name of names.slice(0,3)){
  const provider=map.get(name);
  if(!provider)continue;
  const stamp=new Date(now()).toISOString(),model=provider.id.slice(name.length+1);
  const claimed=await db.prepare(`INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model)
   VALUES(?,?,'running',?,?) ON CONFLICT(provider) DO UPDATE SET day=excluded.day,status='running',
   attempted_at=excluded.attempted_at,model=excluded.model,finished_at=NULL,answer=NULL,error=NULL
   WHERE (ai_provider_diagnostics.status='deferred' AND julianday(ai_provider_diagnostics.attempted_at)<=julianday(excluded.attempted_at,'-15 minutes')) OR ai_provider_diagnostics.model<>excluded.model OR
   (ai_provider_diagnostics.status='failed' AND (ai_provider_diagnostics.error='timeout' OR ai_provider_diagnostics.error LIKE 'Provider unavailable: 5%' OR ai_provider_diagnostics.error LIKE 'Provider unavailable: 429%' OR ai_provider_diagnostics.error LIKE 'HTTP 5%' OR ai_provider_diagnostics.error LIKE 'HTTP 429%')
   AND julianday(ai_provider_diagnostics.attempted_at)<julianday(excluded.attempted_at,'-3 hours')) OR
   (ai_provider_diagnostics.status<>'verified' AND ai_provider_diagnostics.day<excluded.day
   AND (ai_provider_diagnostics.status<>'running' OR
   julianday(ai_provider_diagnostics.attempted_at)<julianday(excluded.attempted_at,'-2 minutes')))`)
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
 return {status:names.length>3?"diagnostic_queue_pending":"no_due_diagnostic"};
}


