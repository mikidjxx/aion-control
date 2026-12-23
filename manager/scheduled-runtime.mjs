import {scheduledSlot} from "./scheduler-policy.mjs";
import {createQuota} from "./global-quota.mjs";
import {createProductionBridge} from "./production-bridge.mjs";
import {cloudProvider} from "./cloud-providers.mjs";
import {edgeProvider} from "./edge-provider.mjs";
import {alternativeProvider} from "./alternative-providers.mjs";
export function configuredProviders(env){
 env={...env,AION_OPENROUTER_KEY:env.AION_OPENROUTER_KEY||env.OPENROUTER_API_KEY};
 const providers=[];
 if(env.AI&&env.AION_EDGE_ZERO_SPEND==="confirmed"&&typeof env.AION_EDGE_MODEL==="string"){
 providers.push(edgeProvider({ai:env.AI,model:env.AION_EDGE_MODEL,hardZeroSpend:true,maxRequests:8}));
 }
 for(const vendor of ["groq","openrouter","gemini"]){
 const prefix="AION_"+vendor.toUpperCase();
 if(env[prefix+"_ZERO_SPEND"]==="confirmed"&&env[prefix+"_KEY"]&&env[prefix+"_MODEL"]){
 const p=cloudProvider({vendor,model:env[prefix+"_MODEL"],key:env[prefix+"_KEY"],freePlanConfirmed:true,publicDataOnly:true,maxRequests:8});
 if(p.enabled)providers.push(p);
 }
 }
 for(const vendor of ["cerebras","sambanova","huggingface","together","deepinfra","fireworks","mistral"]){
  const prefix="AION_"+vendor.toUpperCase();
  if(env[prefix+"_ZERO_SPEND"]!=="confirmed"||env[prefix+"_COMPATIBILITY"]!=="confirmed"||!env[prefix+"_KEY"]||!env[prefix+"_MODEL"])continue;
  const p=alternativeProvider({vendor,model:env[prefix+"_MODEL"],key:env[prefix+"_KEY"],hardZeroSpend:true,compatibilityVerified:true,publicDataOnly:true,maxRequests:8});
  if(p.enabled)providers.push(p);
 }
 return providers;
}
export async function scheduledCycle(env,scheduledTime){
 if(scheduledSlot(scheduledTime)===null)return {status:"stale_schedule"};
 if(!(env.AION_DB||env.DB))return {status:"storage_unavailable"};
 if(env.AION_SCHEDULER_ENABLED!=="yes")return {status:"disabled"};
 let providers=configuredProviders(env);
 if(env.AION_D1_ROUTING==="yes"){
  const {results}=await (env.AION_DB||env.DB).prepare("SELECT provider,priority FROM ai_infrastructure WHERE enabled=1 AND zero_cost_verified=1 ORDER BY priority,provider").all();
  const order=new Map(results.map((r,i)=>[r.provider,i]));
  const name=p=>{const n=p.id.split(":")[0];return n==="edge"?"cloudflare":n;};
  providers=providers.filter(p=>order.has(name(p))).sort((a,b)=>order.get(name(a))-order.get(name(b)));
 }
 if(providers.length<2)return {status:"insufficient_providers",configured:providers.length};
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return {status:"quota_review_required"};
 const dailyLimit=Number(env.AION_DAILY_CALL_LIMIT);
 if(!Number.isSafeInteger(dailyLimit)||dailyLimit<1||dailyLimit>10000)return {status:"quota_configuration_required"};
 const quota=await createQuota((env.AION_DB||env.DB),{dailyLimit});
 const bridge=await createProductionBridge({db:(env.AION_DB||env.DB),providers:providers.map(p=>quota.wrap(p))});
 return bridge.tick({now:scheduledTime,publicDataReviewed:true});
}
