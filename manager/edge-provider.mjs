// Reasoning models must leave room for the visible answer inside max_tokens.
export function edgeOptions(model){
 if(model.startsWith("@cf/google/gemma-4"))return {chat_template_kwargs:{enable_thinking:false}};
 if(model.startsWith("@cf/openai/gpt-oss"))return {reasoning_effort:"low"};
 return {};
}
// Workers AI returns {response} for older models and chat completions for current ones.
export function edgeText(r){
 const raw=r?.response??r?.choices?.[0]?.message?.content??r?.output_text;
 return Array.isArray(raw)?raw.map(x=>typeof x==="string"?x:x?.text??"").join(""):raw;
}
// Disabled unless operator confirms a hard zero-spend account limit.
export function edgeProvider({ai,model,hardZeroSpend=false,maxRequests=0}){
 if(typeof model!=="string"||!model.startsWith("@cf/")||!Number.isSafeInteger(maxRequests)||maxRequests<0)throw Error("Invalid configuration");
 let remaining=maxRequests;
 const enabled=hardZeroSpend===true&&typeof ai?.run==="function"&&remaining>0;
 return {id:"cloudflare:"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],async complete({measure,role,input,maxTokens,signal}){
 if(!enabled||remaining<=0||signal?.aborted)throw Error("Unavailable");
 remaining--;
 const r=await ai.run(model,{messages:[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800),stream:false,...edgeOptions(model)});
 measure?.(r?.usage);const output=edgeText(r);
 if(output==null||output==="")throw Error("empty_response");
 if(typeof output!=="string")throw Error("Unsupported response");return output;
 }};
}
// Published Workers AI neuron rates per million tokens, reviewed 2026-12-29.
// https://developers.cloudflare.com/workers-ai/platform/pricing/
// Text-only estimate; not a hard billing guarantee or a vision estimator.
export function estimateTextNeurons(model,inputTokens,outputTokens){
 if(model!=="@cf/google/gemma-4-26b-a4b-it")return null;
 if(![inputTokens,outputTokens].every(n=>Number.isSafeInteger(n)&&n>=0))return null;
 return Math.ceil((inputTokens*9091+outputTokens*27273)/1000000);
}

// Conservative local estimate including serialized system and user messages.
// UTF-8 bytes plus template allowance are a heuristic, not tokenizer telemetry.
export function estimateEdgeRequest(model,{role,input,maxTokens}){
 if(typeof role!=="string"||typeof input!=="string")return null;
 const output=Math.min(maxTokens||1000,1800);
 if(!Number.isSafeInteger(output)||output<1)return null;
 const messages=[{role:"system",content:"Advisory text only. Role: "+role},{role:"user",content:input}];
 return estimateTextNeurons(model,new TextEncoder().encode(JSON.stringify(messages)).length+256,output);
}
