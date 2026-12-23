import {learn} from "./documentation.mjs";
export const localNames=["ollama","llamacpp","vllm","lmstudio","localai","sglang"];
export function localProviders(env){
 const result=[];
 const extra=learn(env.AION_PROVIDER_OPENAPI).map(row=>row[0]).filter(name=>name.startsWith("local_"));
 for(const name of [...localNames,...extra]){
  const prefix="AION_"+name.toUpperCase(),host=env[prefix+"_HOST"],model=env[prefix+"_MODEL"];
  if(typeof host?.fetch!=="function"||typeof model!=="string"||!model.trim()||env[prefix+"_ZERO_SPEND"]!=="confirmed"||env[prefix+"_COMPATIBILITY"]!=="confirmed")continue;
  result.push({id:name+":"+model,enabled:true,zeroCostVerified:true,capabilities:["analysis","planning","review"],
   async complete({role,input,signal,maxTokens,measure}){
    const r=await host.fetch("https://local.internal/v1/chat/completions",{method:"POST",signal,redirect:"error",headers:{"Content-Type":"application/json"},
     body:JSON.stringify({model,stream:false,max_tokens:Math.min(maxTokens||1000,1800),messages:[{role:"system",content:"Advisory text only. "+(role||"")},{role:"user",content:input}]})});
    if(!r.ok)throw Error("Local engine unavailable");
    const data=await r.json(),answer=data.choices?.[0]?.message?.content;
    measure?.(data.usage);
    if(typeof answer!=="string"||!answer.trim())throw Error("Invalid response");
    return answer;
   }});
 }
 return result;
}
