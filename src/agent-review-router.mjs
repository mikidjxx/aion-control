import {agentReviewProviders} from "../manager/routes.mjs";
import {rotation,account} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {parseReview} from "./adviser.mjs";

// The same reviewed D1 ceilings apply to the main agents and the optional cognitive manager.
export async function routeAgentReview(env,agent,brief,{fetcher=fetch,now=Date.now,timeoutMs=45000}={}){
 const attempts=[],finish=(status)=>({status,attempts,authorizedAction:false});
 if(env.AION_PAUSED==="true"||env.AION_D1_ROUTING!=="yes")return finish("disabled");
 if(!brief?.items?.length)return finish("no_candidates");
 const db=env.DB,map=new Map(agentReviewProviders(env,agent,fetcher).map(p=>[p.id.split(":")[0],p]));
 if(!map.size)return finish("local_fallback");
 for(const name of await rotation(db)){
  const provider=map.get(name);
  if(!provider||attempts.length>=2)continue;
  if(!await reserveProvider(env,name,now()))continue;
  const started=now(),signal=AbortSignal.timeout(timeoutMs);
  try{
   const result=await account(env,name,async measure=>{
    let abort;
    const timeout=new Promise((_,reject)=>{
     abort=()=>reject(Error("timeout"));signal.addEventListener("abort",abort,{once:true});
    });
    try{
     const raw=await Promise.race([provider.complete({role:brief.messages[0].content,input:brief.messages[1].content,maxTokens:1500,signal,measure}),timeout]);
     return (brief.parse??parseReview)(raw,brief);
    }finally{signal.removeEventListener("abort",abort);}
   });
   attempts.push({provider:name,status:"advice",elapsedMs:Math.max(0,now()-started)});
   return {...result,provider:name,model:provider.id.slice(name.length+1),attempts};
  }catch(e){
   const error=/^(HTTP [0-9]{3}|Provider unavailable: [0-9]{3}|timeout|invalid_response|empty_response|unsupported_evidence)$/.test(e?.message)?e.message:"provider_error";
   attempts.push({provider:name,status:"unavailable",error,elapsedMs:Math.max(0,now()-started)});
  }
 }
 return finish(attempts.length?"unavailable":"local_fallback");
}
