import {scheduledSlot} from "./scheduler-policy.mjs";
import {wrapProvider} from "./provider-quota.mjs";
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
  const day=new Date().toISOString().slice(0,10),minute=Math.floor(Date.now()/60000);
  const {results}=await (env.AION_DB||env.DB).prepare("SELECT i.provider,i.priority,i.successful_calls,i.failed_calls,l.daily_limit,l.minute_limit,COALESCE(q.used,0) AS used,CASE WHEN q.minute=? THEN q.minute_used ELSE 0 END AS minute_used FROM ai_infrastructure i JOIN ai_provider_limits l ON l.provider=i.provider LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=? WHERE i.enabled=1 AND i.zero_cost_verified=1 AND l.reviewed=1").bind(minute,day).all();
  const eligible=(results||[]).filter(r=>r.used<r.daily_limit&&r.minute_used<r.minute_limit);
  const score=r=>((r.successful_calls+2)/(r.successful_calls+r.failed_calls+4))*(1-r.used/r.daily_limit)/(1+Math.max(0,r.priority)/10);
  eligible.sort((a,b)=>score(b)-score(a)||a.provider.localeCompare(b.provider));
  const order=new Map(eligible.map((r,i)=>[r.provider,i]));
  const name=p=>{const n=p.id.split(":")[0];return n==="edge"?"cloudflare":n;};
  providers=providers.filter(p=>order.has(name(p))).sort((a,b)=>order.get(name(a))-order.get(name(b)));
 }
 if(providers.length<2)return {status:"insufficient_providers",configured:providers.length};
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return {status:"quota_review_required"};
 const bridge=await createProductionBridge({db:(env.AION_DB||env.DB),providers:providers.map(p=>wrapProvider(env,p))});
 return bridge.tick({now:scheduledTime,publicDataReviewed:true});
}
