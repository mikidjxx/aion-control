import {scheduledSlot} from "./scheduler-policy.mjs";
import {wrapProvider} from "./provider-quota.mjs";
import {createProductionBridge} from "./production-bridge.mjs";
import {ranked} from "./accounting.mjs";
import {configuredProviders} from "./routes.mjs";
export {configuredProviders};
export async function scheduledCycle(env,scheduledTime){
 if(env.AION_PAUSED==="true")return {status:"paused"};
 if(scheduledSlot(scheduledTime)===null)return {status:"stale_schedule"};
 if(!(env.AION_DB||env.DB))return {status:"storage_unavailable"};
 if(env.AION_SCHEDULER_ENABLED!=="yes")return {status:"disabled"};
 let providers=configuredProviders(env);
 if(env.AION_D1_ROUTING==="yes"){
  const order=new Map((await ranked(env.AION_DB||env.DB)).map((name,i)=>[name,i]));
  const name=p=>{const n=p.id.split(":")[0];return n==="edge"?"cloudflare":n;};
  providers=providers.filter(p=>order.has(name(p))).sort((a,b)=>order.get(name(a))-order.get(name(b)));
 }
 if(providers.length<2)return {status:"insufficient_providers",configured:providers.length};
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return {status:"quota_review_required"};
 const bridge=await createProductionBridge({db:(env.AION_DB||env.DB),providers:providers.map(p=>wrapProvider(env,p))});
 return bridge.tick({now:scheduledTime,publicDataReviewed:true});
}
