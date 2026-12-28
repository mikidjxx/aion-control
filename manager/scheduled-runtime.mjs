import {scheduledBenchmark} from "./benchmark-scheduled.mjs";
import {isScout,scoutDiagnosticVerified} from "./scout-providers.mjs";
import {scheduledSlot} from "./scheduler-policy.mjs";
import {wrapProvider} from "./provider-quota.mjs";
import {inventory} from "./accounting.mjs";
import {syncContracts} from "./provider-contracts.mjs";
import {ensureScoutRegistry,activateAttestedScouts} from "./infrastructure-registry.mjs";
import {configuredProviders} from "./routes.mjs";
import {teamPlan} from "./team-plan.mjs";
import {teamEval,evalCount} from "./team-eval.mjs";
export {configuredProviders};
// Measured tasks fill idle runs until there are twelve results, then once every three hours to notice changes.
const evalWarmup=12,evalEvery=36;
// Prefer proven engines without removing eligible fallback engines.
function proven(rows,providers){
 const byName=new Map(rows.map(p=>[p.provider,p]));
 const score=p=>{const r=byName.get(p.id.split(":")[0]);if(!r)return 0;const ok=Number(r.successful_calls)||0,fail=Number(r.failed_calls)||0;return (ok+1)/(ok+fail+2);};
 return [...providers].sort((a,b)=>score(b)-score(a));
}
// The engines that may be called now, each behind its own quota. The daily review of the system uses them too.
export async function readyEngines(env,{allowSingle=false}={}){
 const db=env.AION_DB||env.DB;
 let providers=configuredProviders(env),rows=null;
 if(env.AION_D1_ROUTING==="yes"){
  await ensureScoutRegistry(db);
  await syncContracts(db);
  // Enroll newly attested accounts even if the radar diagnostic cron is delayed.
  await activateAttestedScouts(env,providers);
  rows=(await inventory(db)).filter(p=>p.eligible&&!["diagnostic_pending","diagnostic_failed"].includes(p.status)&&(!isScout(p.provider)||scoutDiagnosticVerified(p)));
  const names=new Set(rows.map(p=>p.provider));
  providers=providers.filter(p=>names.has(p.id.split(":")[0]));
 }
 if(providers.length<(allowSingle?1:2))return {status:"insufficient_providers",configured:providers.length};
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return {status:"quota_review_required"};
 return {status:"ready",providers:(rows?proven(rows,providers):providers).map(p=>wrapProvider(env,p)),
  left:Object.fromEntries((rows??[]).map(p=>[p.provider,p.remaining/p.cap]))};
}
// Runs with every five-minute cron, and calls an engine only when there is something useful to do.
export async function scheduledCycle(env,scheduledTime){
 if(env.AION_PAUSED==="true")return {status:"paused"};
 const slot=scheduledSlot(scheduledTime);
 if(slot===null)return {status:"stale_schedule"};
 if(!(env.AION_DB||env.DB))return {status:"storage_unavailable"};
 if(env.AION_SCHEDULER_ENABLED!=="yes")return {status:"disabled"};
 const db=env.AION_DB||env.DB;
 const ready=await readyEngines(env,{allowSingle:true});
 if(ready.status!=="ready")return ready;
 const {providers,left}=ready;
 const team=await teamPlan({db,env,providers,slot,left});
 if(team.status!=="no_eligible_opportunity")return team;
 if(providers.length>=2&&env.AION_TEAM_EVAL!=="off"&&(slot%evalEvery===0||await evalCount(db)<evalWarmup))return teamEval({db,providers,slot});
 if(env.AION_INDIVIDUAL_BENCHMARK==="yes"&&env.AION_D1_ROUTING==="yes")return scheduledBenchmark({db,providers,slot,left});
 return {status:"no_work"};
}
