// Operator-managed local servers. No automatic downloads or external endpoints.
const ports=Object.freeze({llamacpp:8080,vllm:8000,lmstudio:1234,localai:8081,sglang:30000});
export function offlineProvider({vendor,model,approved=false,fetchImpl=fetch}){
 if(!Object.hasOwn(ports,vendor)||typeof model!=="string"||!model.trim())throw Error("Invalid configuration");
 return {id:vendor+":"+model,enabled:approved===true,zeroCostVerified:approved===true,capabilities:["analysis","planning","review"],async complete({role,input,signal,maxTokens}){
 if(approved!==true||signal?.aborted)throw Error("Local provider unavailable");
 const r=await fetchImpl("http://127.0.0.1:"+ports[vendor]+"/v1/chat/completions",{method:"POST",redirect:"error",signal,headers:{"Content-Type":"application/json"},body:JSON.stringify({model,messages:[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800),stream:false})});
 if(!r.ok)throw Error("Local inference unavailable");
 const data=await r.json();const output=data.choices?.[0]?.message?.content;
 if(typeof output!=="string"||!output.trim())throw Error("Invalid response");return output;
 }};
}
// Ports are proposed local configuration, not guaranteed server defaults.
// Local hardware and electricity are not free; approval is required.
