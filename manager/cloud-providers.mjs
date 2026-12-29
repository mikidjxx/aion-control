import {providerHttpError} from "./provider-retry.mjs";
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
export const openrouterFree=Object.freeze(["nvidia/nemotron-3.5-super-vl:free","nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free","nvidia/nemotron-3.5-lightning:free"]);
// Requesty's own free models, tried in order when one is missing from its catalog. All cost zero, and an
// account without credit cannot be billed.
export const requestyFree=Object.freeze(["nvidia/nemotron-3-ultra-550b-a55b","google/gemma-4-31b-it","nvidia/nemotron-3.5-lightning-30b-a3b"]);
// The free SEA-LION key may serve other chat models too, so what one writes another can check. The set changes over time and
// depends on the key, so its own list decides: another family first, then another version.
// They share ten calls a minute: a call to the second model is reserved and counted as "sealion".
export const SEALION_SECOND="sealion-second";
const familyOf=id=>id.toLowerCase().match(/qwen|llama|gemma|apertus|mistral/)?.[0]??id;
export function pickSecond(ids,first){
 const chat=ids.filter(id=>typeof id==="string"&&/sea-lion/i.test(id)&&!/guard|embed|bert|rerank|vision|audio/i.test(id)&&id!==first);
 return chat.find(id=>familyOf(id)!==familyOf(first??""))??chat[0]??null;
}
export async function sealionSecond(key,first,fetchImpl=fetch){
 const r=await fetchImpl("https://api.sea-lion.ai/v1/models",{redirect:"error",headers:{Authorization:"Bearer "+key},signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw providerHttpError(r);
 return pickSecond(((await r.json()).data??[]).map(x=>x?.id),first);
}
// Nemotron can answer without reasoning first. With "low" it spent the whole answer on it: empty_response, about 2,300 tokens each.
// Models whose reasoning is mandatory reject this, so every other one keeps "low".
const quiet=models=>models.every(m=>m.startsWith("nvidia/nemotron"))?{enabled:false}:{effort:"low",exclude:true};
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
 const enabled=(!!key||keyless.includes(vendor))&&freePlanConfirmed===true&&publicDataOnly===true&&maxRequests>0&&(vendor!=="blockrun"||blockrunFree.includes(model)&&!key)&&(vendor!=="requesty"||requestyFree.includes(model))&&(!["openrouter","kilo"].includes(vendor)||model.endsWith(":free")||(vendor==="openrouter"&&model==="openrouter/free"));
 let remaining=maxRequests;
 const messagesFor=({role,input})=>[{role:"system",content:"Advisory analysis only. No external actions. Role: "+role},{role:"user",content:input}];
 const fitsInput=({role,input,maxTokens})=>vendor!=="groq"||new TextEncoder().encode(JSON.stringify(messagesFor({role,input}))).length+Math.min(maxTokens||1000,1800)<=8000;
 return {id:vendor+":"+model,enabled,zeroCostVerified:enabled,capabilities:["analysis","planning","review"],fitsInput,async complete({measure,role,input,signal,maxTokens}){
 if(!enabled||remaining<=0)throw Error("Provider disabled or session quota exhausted");
 if(!fitsInput({role,input,maxTokens}))throw Error("input_too_large");
 remaining--;
 const body={model,messages:messagesFor({role,input}),max_tokens:Math.min(maxTokens||1000,1800)};
 if(vendor==="openrouter"){
  if(model==="openrouter/free"&&Array.isArray(freeModels)&&freeModels.length&&freeModels.every(m=>typeof m==="string"&&m.endsWith(":free"))){delete body.model;body.models=freeModels.slice(0,3);}
  body.provider={max_price:{prompt:0,completion:0}};
  // Free models often reason first; keep that short so the answer fits in max_tokens.
  body.reasoning=quiet(body.models??[model]);
 }
 // More room than the default (tried with 2,800 tokens) turned its few empty answers into many 45-second timeouts.
 if(vendor==="kilo")body.reasoning=quiet([model]);
 if(vendor==="requesty")body.reasoning_effort="low";
 if(vendor==="sealion")body.chat_template_kwargs=/llama/i.test(model)?{thinking_mode:"off"}:{enable_thinking:false};
 if(vendor==="zai")body.thinking={type:"disabled"};
 if(vendor==="groq"){
  body.max_completion_tokens=body.max_tokens;delete body.max_tokens;
  if(model.startsWith("openai/gpt-oss"))Object.assign(body,{reasoning_effort:"low",include_reasoning:false});
 }
 const send=()=>fetchImpl(endpoints[vendor],{method:"POST",redirect:"error",signal,headers:{...(key?{Authorization:"Bearer "+key}:{}),"Content-Type":"application/json"},body:JSON.stringify(body)});
 // Exactly one outbound completion per reservation. Use provider's own free-only router for changing lineups.
 const r=await send();
 if(!r.ok)throw Object.assign(providerHttpError(r),{detail:await refusal(r)});
 const data=await r.json();measure?.(data.usage);let output=data.choices?.[0]?.message?.content;
 if(vendor==="sealion"&&typeof output==="string")output=output.replace(/^[\s\S]*<\/think>/,"").trim();
 if(output==null||output==="")throw Error("empty_response");
 if(typeof output!=="string")throw Error("Invalid response");return output;
 }};
}
