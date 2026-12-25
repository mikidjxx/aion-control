const endpoints={groq:"https://api.groq.com/openai/v1/chat/completions",openrouter:"https://openrouter.ai/api/v1/chat/completions",gemini:"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",zai:"https://api.z.ai/api/paas/v4/chat/completions",ovhcloud:"https://oai.endpoints.kepler.ai.cloud.ovh.net/v1/chat/completions",requesty:"https://router.requesty.ai/v1/chat/completions",sealion:"https://api.sea-lion.ai/v1/chat/completions",kilo:"https://ai-gateway.kilo.ai/api/v1/chat/completions",inferaft:"https://inferaft.com/v1/chat/completions",blockrun:"https://blockrun.ai/api/v1/chat/completions"};
export const freeVendors=Object.freeze(Object.keys(endpoints));
// They document anonymous calls to free models, limited per IP address: OVHcloud 2 per minute and model,
// Kilo 200 per hour, BlockRun 100 per hour. Without an account nothing can be billed.
export const keyless=Object.freeze(["ovhcloud","kilo","blockrun"]);
// The models BlockRun gives without key or wallet (https://blockrun.ai/free, 2026-12-25). A busy one is answered by another
// free one. Any other name is refused here, because it would ask for a payment.
export const blockrunFree=Object.freeze(["nvidia/nemotron-3.5-lightning","nvidia/nemotron-3-ultra-550b","nvidia/nemotron-3-super-120b","nvidia/nemotron-3.5-bolt","nvidia/minimax-m3.1-flash","stepfun/step-5-preview"]);
// Used until the Technology Scout has measured better ones (src/tech-scout.mjs).
// The free router often lands on a saturated model. Name general-purpose free models so a 429 moves on to
// the next one. OpenRouter accepts at most three; every entry must end in ":free".
export const openrouterFree=Object.freeze(["nvidia/nemotron-3-ultra-550b-a55b:free","z-ai/glm-5.3:free","prime-intellect/intellect-4:free"]);
// Requesty's own free models, tried in order when one is missing from its catalog. All cost zero, and an
// account without credit cannot be billed.
export const requestyFree=Object.freeze(["nvidia/nemotron-3-ultra-550b-a55b","google/gemma-4-31b-it","nvidia/nemotron-3.5-lightning-30b-a3b"]);
// Why an engine refused a call, as one of a few fixed words: its own text is never stored or shown.
async function refusal(r){
 if(![401,403,404].includes(r.status))return null;
 const text=await r.text().catch(()=>"");
 if(r.status===404&&/data policy|privacy|guardrail/i.test(text))return "privacy_setting";
 if(r.status===404&&/no (?:allowed )?(?:endpoints|providers)/i.test(text))return "no_free_endpoint";
 if(r.status===404&&/unavailable for free/i.test(text))return "no_longer_free";
 if(r.status===404&&/restriction/i.test(text))return "account_restricted";
 if(r.status===404)return /not supported|no longer available/i.test(text)?"model_not_listed":"model_not_found";
 if(/invalid (?:authorization|api.?key|token)|unauthori[sz]ed/i.test(text))return "invalid_key";
 if(/restricted/i.test(text))return "account_restricted";
 if(/IP address/i.test(text))return "ip_not_allowed";
 if(/blocked by policy|not (?:approved|allowed)/i.test(text))return "model_blocked";
 return "unknown_refusal";
}
export function cloudProvider({vendor,model,key,freePlanConfirmed=false,publicDataOnly=false,maxRequests=0,fetchImpl=fetch,freeModels=null}){
 if(!Object.hasOwn(endpoints,vendor)||typeof model!=="string"||!model||!Number.isSafeInteger(maxRequests)||maxRequests<0)throw Error("Invalid configuration");
 const enabled=(!!key||keyless.includes(vendor))&&freePlanConfirmed===true&&publicDataOnly===true&&maxRequests>0&&(vendor!=="blockrun"||blockrunFree.includes(model)&&!key)&&(!["openrouter","kilo"].includes(vendor)||model.endsWith(":free")||(vendor==="openrouter"&&model==="openrouter/free"));
 let remaining=maxRequests;
 return {id:vendor+":"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],async complete({measure,role,input,signal,maxTokens}){
 if(!enabled||remaining<=0)throw Error("Provider disabled or session quota exhausted");
 remaining--;
 const body={model,messages:[{role:"system",content:"Advisory analysis only. No external actions. Role: "+role},{role:"user",content:input}],max_tokens:Math.min(maxTokens||1000,1800)};
 if(vendor==="openrouter"){
  if(model==="openrouter/free"){delete body.model;body.models=freeModels?.length&&freeModels.every(m=>m.endsWith(":free"))?freeModels.slice(0,3):[...openrouterFree];}
  body.provider={max_price:{prompt:0,completion:0}};
  // Free models often reason first; keep that short so the answer fits in max_tokens.
  body.reasoning={effort:"low",exclude:true};
 }
 // More room than the default (tried with 2,800 tokens) turned its few empty answers into many 45-second timeouts.
 if(vendor==="kilo")body.reasoning={effort:"low",exclude:true};
 if(vendor==="requesty")body.reasoning_effort="low";
 if(vendor==="sealion")body.chat_template_kwargs={enable_thinking:false};
 if(vendor==="zai")body.thinking={type:"disabled"};
 if(vendor==="groq"){
  body.max_completion_tokens=body.max_tokens;delete body.max_tokens;
  if(model.startsWith("openai/gpt-oss"))Object.assign(body,{reasoning_effort:"low",include_reasoning:false});
 }
 const send=()=>fetchImpl(endpoints[vendor],{method:"POST",redirect:"error",signal,headers:{...(key?{Authorization:"Bearer "+key}:{}),"Content-Type":"application/json"},body:JSON.stringify(body)});
 let r=await send();
 if(vendor==="requesty")for(const next of requestyFree.filter(m=>m!==model)){
  if(r.status!==404)break;
  body.model=next;r=await send();
 }
 // One model leaving the free list makes the whole request fail: let OpenRouter pick any other free one.
 if(vendor==="openrouter"&&r.status===404&&body.models){delete body.models;body.model="openrouter/free";r=await send();}
 if(!r.ok)throw Object.assign(Error("Provider unavailable: "+r.status),{detail:await refusal(r)});
 const data=await r.json();measure?.(data.usage);const output=data.choices?.[0]?.message?.content;
 if(output==null||output==="")throw Error("empty_response");
 if(typeof output!=="string")throw Error("Invalid response");return output;
 }};
}
