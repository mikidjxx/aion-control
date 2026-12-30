import {providerHttpError} from "./provider-retry.mjs";
import {researchNames,researchServices,researchKey,researchCredentialState,serviceDiagnosticVerified} from "./research-services.mjs";
// Reviewed, fixed endpoints. No discovered URL, model, credential or paid fallback can enter this adapter.
export const scoutProviders=Object.freeze({
 freeagent:Object.freeze({url:"https://api.freeagent.cv/v1/chat/completions",model:"fa-smart",source:"https://freeagent.cv/",official:{minute:60,tokensDay:200000},day:10,minute:2}),
 talos:Object.freeze({url:"https://talosapi.com/v1/chat/completions",model:"llama-3.3-70b:free",source:"https://talosapi.com/pricing/free",official:{},day:10,minute:2}),
 gonka:Object.freeze({url:"https://proxy.gonkabroker.com/v1/chat/completions",model:"deepseek-ai/DeepSeek-V4-Flash-0731",source:"https://gonkabroker.com/free-llm-api/",official:{tokensMonth:1000000},day:2,minute:1}),
 aether:Object.freeze({url:"https://api.aethercomputee.com/v1/chat/completions",model:"qwen-4-35b",source:"https://aethercomputee.com/docs",official:{minute:5,tokensDay:5000000,tokensMonth:50000000},day:60,minute:2}),
 // Account-only free capacity. Fixed models; no model chosen by an agent may enter these adapters.
 // drawings: calls of the day kept for the studio's pictures (about 1,000 tokens each), so that text cannot use up the pool.
 freeai:Object.freeze({url:"https://api.free.ai/v1/chat/",model:"qwen7b",source:"https://free.ai/developer/",official:{minute:60,tokensDay:30000,requestsMonth:1000},day:20,drawings:18,minute:1}),
 modelscope:Object.freeze({url:"https://api-inference.modelscope.ai/v1/chat/completions",model:"Qwen/Qwen4-35B-A3B",source:"https://www.modelscope.ai/models/Qwen/Qwen4-35B-A3B",official:{},day:2,minute:1}),
 // Three free models share 50 requests and 200,000 tokens a day; past the limit it answers with an error, never a paid reply.
 clod:Object.freeze({url:"https://api.clod.io/v1/chat/completions",model:"clod/gemma-4-31b-it",source:"https://clod.io/pricing",official:{day:50,tokensDay:200000},day:47,minute:3}),
 kitani:Object.freeze({url:"https://api.kitani.ai/v1/chat/completions",model:"qwen/qwen4-35b-a3b",source:"https://admin.kitani.ai/docs/free-tier",official:{day:200,minute:20},day:190,minute:19}),
 // FreeAI.com is not Free.ai: other company, other key. Its free routes only ever choose between models at $0.
 freeaicom:Object.freeze({url:"https://www.freeai.com/api/v1/chat/completions",model:"auto/chat:free",source:"https://www.freeai.com/docs",official:{},day:1000,minute:4}),
 // The published 10M tokens a week assume 95.5% cached input, counted at 2%. AION's calls are uncached: about 640,000 a week.
 dlnew:Object.freeze({url:"https://api.dl.new/v1/chat/completions",model:"deepseek/deepseek-v4.1-flash-1214",source:"https://dl.new/free",official:{},day:60,minute:2}),
 // "exact" keeps the request on this $0 model: no replacement by another one.
 // 2026-12-28: catalog https://inferall.ai/models lists Lightning at $0 in/out and the older Ultra as down. Exact routing prevents paid fallback.
 inferall:Object.freeze({url:"https://api.inferall.ai/v1/chat/completions",model:"nvidia/nemotron-3.5-lightning-30b-a3b",source:"https://inferall.ai/docs/rate-limits",official:{day:25},day:23,minute:1,headers:Object.freeze({"X-Inferall-Routing":"exact"})})
});
export const scoutNames=Object.freeze(Object.keys(scoutProviders));
export const isScout=name=>Object.hasOwn(scoutProviders,name);
export const MAX_INPUT_BYTES=12000, MAX_OUTPUT_TOKENS=1800;
// A single optional secret saves Worker bindings. It is an explicit account-level attestation,
// never a proof of live inference. Individual secrets require their own explicit attestation.
const validKey=key=>typeof key==="string"&&key.trim()===key&&key.length>0&&key.length<=2048&&!/[\s\x00-\x1f\x7f]/.test(key);
function packedItem(env,name){
 if(typeof env.AION_SCOUT_KEYS==="string"&&env.AION_SCOUT_KEYS.length<=5120){
  try{return JSON.parse(env.AION_SCOUT_KEYS)?.[name]}catch{}
 }
}
const extraAliases={talos:["TALOSAPI_API_KEY","TALOS-API-KEY"],gonka:["GONKABROKER_API_KEY","GONKA_BROKER_API_KEY"],aether:["AETHERCOMPUTEE_API_KEY"],freeaicom:["FREEAI_API_KEY"]};
function keyState(env,name){
 const prefix="AION_"+name.toUpperCase(),canonical=env[prefix+"_KEY"],packed=packedItem(env,name);
 // FREEAI_API_KEY belongs to FreeAI.com and must never be sent to Free.ai.
 const names=[prefix+"_KEY",...(name==="freeai"?[]:[name.toUpperCase()+"_API_KEY"]),...(extraAliases[name]??[])];
 const aliases=[...new Set(names.slice(1).map(n=>env[n]).filter(validKey))];
 const aliasConflict=canonical==null&&aliases.length>1;
 const individual=canonical??(aliasConflict?null:aliases[0]);
 return {present:validKey(canonical)||aliases.length>0||validKey(packed?.key),individual,packed,aliasConflict,names,confirmationName:prefix+"_ZERO_SPEND",denied:env[prefix+"_ZERO_SPEND"]==="no",confirmed:env[prefix+"_ZERO_SPEND"]==="confirmed"};
}
export function scoutCredentialState(env,name){
 const s=keyState(env,name);
 return {keyPresent:s.present,aliasConflict:s.aliasConflict,freeConfirmed:!s.denied&&((s.confirmed&&validKey(s.individual))||(s.packed?.freeOnly===true&&validKey(s.packed.key)))};
}
export function scoutDiagnosticVerified(p){
 return isScout(p.provider)&&(p.diagnostic?.status??p.diagnostic_status)==="verified"&&(p.diagnostic?.model??p.diagnostic_model)===scoutProviders[p.provider].model;
}
export function scoutKey(env,name){
 if(!isScout(name)||env.AION_D1_ROUTING!=="yes"||env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return null;
 const {individual,packed,confirmed,denied}=keyState(env,name);
 if(denied)return null;
 if(confirmed&&validKey(individual))return individual;
 return packed?.freeOnly===true&&validKey(packed.key)?packed.key:null;
}
// Metadata only; does not read D1, call a provider or reveal credential values.
export function scoutCatalog(env,rows=null){
 const providers=scoutNames.map(name=>{
  const spec=scoutProviders[name],state=keyState(env,name),row=rows?.find(p=>p.provider===name);
  const approved=!state.denied&&((state.confirmed&&validKey(state.individual))||(state.packed?.freeOnly===true&&validKey(state.packed.key)));
  return {provider:name,type:"model",model:spec.model,source:spec.source,day:spec.day,minute:spec.minute,
   keyPresent:state.present,freeConfirmed:approved,aliasConflict:state.aliasConflict&&!approved,credentialNames:state.names,confirmationName:state.confirmationName,configured:!!scoutKey(env,name),registered:rows?!!row:null,
   enabled:row?!!row.enabled:null,ready:row?!!row.ready:null,registration:row?.status??null,diagnostic:scoutDiagnosticVerified(row??{})?"verified":row?.diagnostic?.status==="verified"?"model_changed":row?.diagnostic?.status??null,diagnosticError:row?.diagnostic?.error??null,
   ok:row?.ok??null,failed:row?.failed??null,blocks:row?.blocks??[]};
 });
 for(const name of researchNames){
  const spec=researchServices[name],row=rows?.find(p=>p.provider===name),prefix="AION_"+name.toUpperCase();
  const {keyPresent,freeConfirmed,aliasConflict,credentialNames,confirmationName}=researchCredentialState(env,name);
  providers.push({provider:name,type:"service",model:spec.model,source:spec.source,day:spec.day,minute:spec.minute,
   keyPresent,freeConfirmed,aliasConflict,configured:!!researchKey(env,name),credentialNames,confirmationName,
   registered:rows?!!row:null,enabled:row?!!row.enabled:null,ready:row?!!row.ready:null,diagnostic:serviceDiagnosticVerified(row??{})?"verified":row?.diagnostic?.status??null,
   ok:row?.ok??null,failed:row?.failed??null,blocks:row?.blocks??[]});
 }
 const sense=rows?.find(p=>p.provider==="aisense");
 providers.push({provider:"aisense",type:"service",model:"UUID pubblico",source:"https://aisense.no/free-public-apis",day:1,minute:1,
  keyPresent:null,freeConfirmed:true,configured:true,registered:rows?!!sense:null,enabled:sense?!!sense.enabled:null,
  ready:sense?!!sense.ready:null,diagnostic:sense?.diagnostic?.status??null,ok:sense?.ok??null,failed:sense?.failed??null,blocks:sense?.blocks??[]});
 return {providers,candidates:[{provider:"svara",name:"Svara",reason:"Adattatore voce implementato; conferma account e test reale richiesti",keyPresent:validKey(env.SVARA_API_KEY)},{provider:"tinker",name:"Tinker",reason:"Adattatore e gratuità account da collaudare",keyPresent:validKey(env.TINKER_API_KEY)},{provider:"lightcanvas",name:"LightCanvas",reason:"Adattatore e gratuità account da collaudare",keyPresent:validKey(env.LIGHTCANVAS_API_KEY)},{provider:"sogni",name:"Sogni",reason:"Controllo conto in sola lettura; generazione bloccata finché il finanziamento gratuito non è provato",keyPresent:validKey(env.SOGNI_API_KEY)},{provider:"vercel",name:"Vercel AI Gateway",reason:"Controllo credito in sola lettura; origine gratuita e blocco ricariche da provare",keyPresent:validKey(env.AI_GATEWAY_API_KEY)},{provider:"opencode",name:"OpenCode Console",reason:"Modelli gratuiti riservati al client OpenCode; API diretta AION non consentita",keyPresent:validKey(env.OPENCODE_API_KEY)},{provider:"deepgram",name:"Deepgram",reason:"Credito audio e blocco fatturazione da verificare",keyPresent:validKey(env.DEEPGRAM_API_KEY)},{provider:"assemblyai",name:"AssemblyAI",reason:"Credito trascrizioni e blocco fatturazione da verificare",keyPresent:validKey(env.ASSEMBLYAI_API_KEY)},{provider:"nvidia",name:"NVIDIA",reason:"API gratuita solo per sviluppo e prove: per produrre serve una licenza a pagamento",keyPresent:validKey(env.NVIDIA_API_KEY)||validKey(env.AION_NVIDIA_KEY)},
  {provider:"aihubmix",name:"AIHubMix",reason:"10 prove in tutto, poi serve una ricarica di almeno 1 dollaro; nessun acquisto autorizzato",keyPresent:validKey(env.AIHUBMIX_API_KEY)||validKey(env.AION_AIHUBMIX_KEY)},
  {provider:"gemini",name:"Gemini",reason:"In Europa i termini di Google chiedono il servizio a pagamento",keyPresent:validKey(env.GEMINI_API_KEY)||validKey(env.AION_GEMINI_KEY)},
  {provider:"sambanova",name:"SambaNova",reason:"Piano gratuito solo per valutazione, non per produrre",keyPresent:validKey(env.SAMBANOVA_API_KEY)||validKey(env.AION_SAMBANOVA_KEY)}],
  routingActive:env.AION_D1_ROUTING==="yes"&&env.AION_PAUSED!=="true",globalQuotaReviewed:env.AION_GLOBAL_QUOTA_REVIEWED==="yes"};
}
export function configuredScoutProviders(env,fetchImpl=fetch){
 if(env.AION_PAUSED==="true")return [];
 return scoutNames.flatMap(name=>{
  const key=scoutKey(env,name);if(!key)return [];
  const spec=scoutProviders[name];let left=8;
  const messagesFor=({role,input})=>[{role:"system",content:"Advisory text only. No external actions. "+role},{role:"user",content:input}];
  const fitsInput=({role,input})=>new TextEncoder().encode(JSON.stringify(messagesFor({role,input}))).length<=(name==="freeai"?8000:MAX_INPUT_BYTES);
  return [{id:name+":"+spec.model,enabled:true,zeroCostVerified:true,capabilities:["analysis","planning","review"],fitsInput,
   async complete({role,input,signal,measure,maxTokens}){
    if(left<=0||signal?.aborted)throw Error("Provider unavailable");
    if(typeof role!=="string"||typeof input!=="string")throw Error("invalid_response");
    if(!fitsInput({role,input}))throw Error("input_too_large");
    const messages=messagesFor({role,input});
    left--;
    const r=await fetchImpl(spec.url,{method:"POST",redirect:"error",signal,headers:{...spec.headers,Authorization:"Bearer "+key,"Content-Type":"application/json"},
     body:JSON.stringify({model:spec.model,messages,stream:false,max_tokens:Number.isSafeInteger(maxTokens)&&maxTokens>0?Math.min(maxTokens,MAX_OUTPUT_TOKENS):1000})});
    if(!r.ok)throw providerHttpError(r);
    const d=await r.json();
    if(name==="freeai"&&d.free_ai_usage){const u=d.free_ai_usage;const used=Math.max(Number(u.tokens_used)||0,Number(u.tokens_charged)||0);measure?.({total_tokens:used});if(u.source!=="self_hosted")throw Error("freeai_unverified_source")}
    else measure?.(d.usage);
    const answer=d.choices?.[0]?.message?.content;
    if(typeof answer!=="string"||!answer.trim())throw Error("empty_response");
    return answer;
   }}];
 });
}
