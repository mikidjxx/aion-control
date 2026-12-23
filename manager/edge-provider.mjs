// Disabled unless operator confirms a hard zero-spend account limit.
export function edgeProvider({ai,model,hardZeroSpend=false,maxRequests=0}){
 if(typeof model!=="string"||!model.startsWith("@cf/")||!Number.isSafeInteger(maxRequests)||maxRequests<0)throw Error("Invalid configuration");
 let remaining=maxRequests;
 const enabled=hardZeroSpend===true&&typeof ai?.run==="function"&&remaining>0;
 return {id:"cloudflare:"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],async complete({measure,role,input,maxTokens,signal}){
 if(!enabled||remaining<=0||signal?.aborted)throw Error("Unavailable");
 remaining--;
 const r=await ai.run(model,{messages:[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800),stream:false});
 measure?.(r?.usage);if(typeof r?.response!=="string")throw Error("Unsupported response");return r.response;
 }};
}
