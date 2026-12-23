import {createProductionBridge} from "./production-bridge.mjs";
import {edgeProvider} from "./edge-provider.mjs";
export function configuredProviders(env){
 const providers=[];
 if(env.AI&&env.AION_EDGE_ZERO_SPEND==="confirmed"&&typeof env.AION_EDGE_MODEL==="string"){
 providers.push(edgeProvider({ai:env.AI,model:env.AION_EDGE_MODEL,hardZeroSpend:true,maxRequests:8}));
 }
 return providers;
}
export async function scheduledCycle(env,scheduledTime){
 if(!env.AION_DB)return {status:"storage_unavailable"};
 if(env.AION_SCHEDULER_ENABLED!=="yes")return {status:"disabled"};
 const providers=configuredProviders(env);
 if(providers.length<2)return {status:"insufficient_providers",configured:providers.length};
 const bridge=await createProductionBridge({db:env.AION_DB,providers});
 return bridge.tick({now:scheduledTime,publicDataReviewed:true});
}
