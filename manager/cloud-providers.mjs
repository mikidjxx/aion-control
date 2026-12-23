const endpoints={groq:"https://api.groq.com/openai/v1/chat/completions",openrouter:"https://openrouter.ai/api/v1/chat/completions",gemini:"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"};
export function cloudProvider({vendor,model,key,freePlanConfirmed=false,publicDataOnly=false,maxRequests=0,fetchImpl=fetch}){
 if(!Object.hasOwn(endpoints,vendor)||typeof model!=="string"||!model||!Number.isSafeInteger(maxRequests)||maxRequests<0)throw Error("Invalid configuration");
 const enabled=!!key&&freePlanConfirmed===true&&publicDataOnly===true&&maxRequests>0&&(vendor!=="openrouter"||(model.endsWith(":free")||model==="openrouter/free"));
 let remaining=maxRequests;
 return {id:vendor+":"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],async complete({measure,role,input,signal,maxTokens}){
 if(!enabled||remaining<=0)throw Error("Provider disabled or session quota exhausted");
 remaining--;
 const body={model,messages:[{role:"system",content:"Advisory analysis only. No external actions. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800)};
 if(vendor==="openrouter"){
  body.provider={allow_fallbacks:false,max_price:{prompt:0,completion:0}};
  // Free models often reason first; keep that short so the answer fits in max_tokens.
  body.reasoning={effort:"low",exclude:true};
 }
 if(vendor==="groq"){
  body.max_completion_tokens=body.max_tokens;delete body.max_tokens;
  if(model.startsWith("openai/gpt-oss"))Object.assign(body,{reasoning_effort:"low",include_reasoning:false});
 }
 const r=await fetchImpl(endpoints[vendor],{method:"POST",redirect:"error",signal,headers:{Authorization:"Bearer "+key,"Content-Type":"application/json"},body:JSON.stringify(body)});
 if(!r.ok)throw Error("Provider unavailable: "+r.status);
 const data=await r.json();measure?.(data.usage);const output=data.choices?.[0]?.message?.content;
 if(output==null||output==="")throw Error("empty_response");
 if(typeof output!=="string")throw Error("Invalid response");return output;
 }};
}
