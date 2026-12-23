// Candidate endpoints; compatibility and account hard spending limits must be verified before enabling.
const endpoints=Object.freeze({cerebras:"https://api.cerebras.ai/v1/chat/completions",sambanova:"https://api.sambanova.ai/v1/chat/completions",huggingface:"https://router.huggingface.co/v1/chat/completions",together:"https://api.together.xyz/v1/chat/completions",deepinfra:"https://api.deepinfra.com/v1/openai/chat/completions",fireworks:"https://api.fireworks.ai/inference/v1/chat/completions",mistral:"https://api.mistral.ai/v1/chat/completions"});
export function alternativeProvider({vendor,model,key,hardZeroSpend=false,compatibilityVerified=false,publicDataOnly=false,maxRequests=0,fetchImpl=fetch}){
 if(!Object.hasOwn(endpoints,vendor)||typeof model!=="string"||!model.trim()||!Number.isSafeInteger(maxRequests)||maxRequests<0)throw Error("Invalid configuration");
 let remaining=maxRequests;
 const enabled=Boolean(key)&&hardZeroSpend===true&&compatibilityVerified===true&&publicDataOnly===true&&remaining>0;
 return {id:vendor+":"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],async complete({measure,role,input,signal,maxTokens}){
 if(!enabled||remaining<=0||signal?.aborted)throw Error("Provider unavailable");
 remaining--;
 const r=await fetchImpl(endpoints[vendor],{method:"POST",redirect:"error",signal,headers:{Authorization:"Bearer "+key,"Content-Type":"application/json"},body:JSON.stringify({model,messages:[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800),stream:false})});
 if(!r.ok)throw Error("Provider unavailable: "+r.status);
 const data=await r.json();measure?.(data.usage);const output=data.choices?.[0]?.message?.content;
 if(typeof output!=="string"||!output.trim())throw Error("Invalid response");return output;
 }};
}
