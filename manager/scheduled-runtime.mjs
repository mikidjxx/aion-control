import {scheduledSlot} from "./scheduler-policy.mjs";
import {wrapProvider} from "./provider-quota.mjs";
import {createProductionBridge} from "./production-bridge.mjs";
import {ranked} from "./accounting.mjs";
import {configuredProviders} from "./routes.mjs";
import {teamPlan} from "./team-plan.mjs";
export {configuredProviders};
// One cycle uses up to 12 model calls, so running every 5 minutes would drain the free daily quotas.
export function managerDue(slot,minutes){
 const n=Number(minutes??120);
 const every=Number.isSafeInteger(n)&&n>=5&&n<=1440?Math.ceil(n/5):24;
 return slot%every===0;
}
export async function scheduledCycle(env,scheduledTime){
 if(env.AION_PAUSED==="true")return {status:"paused"};
 const slot=scheduledSlot(scheduledTime);
 if(slot===null)return {status:"stale_schedule"};
 if(!(env.AION_DB||env.DB))return {status:"storage_unavailable"};
 if(env.AION_SCHEDULER_ENABLED!=="yes")return {status:"disabled"};
 if(!managerDue(slot,env.AION_MANAGER_INTERVAL_MINUTES))return {status:"not_due"};
 let providers=configuredProviders(env);
 if(env.AION_D1_ROUTING==="yes"){
  const order=new Map((await ranked(env.AION_DB||env.DB)).map((name,i)=>[name,i]));
  const name=p=>{const n=p.id.split(":")[0];return n==="edge"?"cloudflare":n;};
  providers=providers.filter(p=>order.has(name(p))).sort((a,b)=>order.get(name(a))-order.get(name(b)));
 }
 if(providers.length<2)return {status:"insufficient_providers",configured:providers.length};
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return {status:"quota_review_required"};
 const db=env.AION_DB||env.DB;
 providers=providers.map(p=>wrapProvider(env,p));
 // Real work first: the generic advisory round runs only when no eligible opportunity is waiting.
 const team=await teamPlan({db,providers,slot});
 if(team.status!=="no_eligible_opportunity")return team;
 const bridge=await createProductionBridge({db,providers});
 return bridge.tick({now:scheduledTime,publicDataReviewed:true});
}
