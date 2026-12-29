import {providerSpecialization,taskLabels} from "./provider-specialization.mjs";
import {configuredScoutProviders,isScout,scoutKey,scoutCredentialState,scoutDiagnosticVerified} from "./scout-providers.mjs";
import {isResearchService,researchKey,researchCredentialState,serviceDiagnosticVerified,researchServices} from "./research-services.mjs";
import {specialists} from "../src/adviser.mjs";
import {localProviders} from "./local-provider.mjs";
import {cloudProvider,freeVendors,keyless} from "./cloud-providers.mjs";
import {edgeProvider} from "./edge-provider.mjs";
import {hordeProvider} from "./horde-provider.mjs";
import {alternativeProvider} from "./alternative-providers.mjs";
const altVendors=["cerebras","sambanova","huggingface","together","deepinfra","fireworks","mistral"];
const present=x=>typeof x==="string"&&!!x.trim();
const legacyModels={groq:"openai/gpt-oss-120b",gemini:"gemini-2.5-flash-lite",openrouter:"openrouter/free",zai:"glm-4.7-flash"};
const conflict=(env,v)=>present(env[v.toUpperCase()+"_API_KEY"])&&present(env["AION_"+v.toUpperCase()+"_KEY"])&&env[v.toUpperCase()+"_API_KEY"]!==env["AION_"+v.toUpperCase()+"_KEY"];
export function configuredProviders(env,fetchImpl=fetch){
 // One secret per engine serves both the agent reviews and the manager.
 env={...env};
 // A confirmed OpenRouter account uses the existing zero-priced router when no model was selected.
 if(env.AION_OPENROUTER_ZERO_SPEND==="confirmed")env.AION_OPENROUTER_MODEL||="openrouter/free";
 for(const v of [...freeVendors,...altVendors]){const k=v.toUpperCase();env["AION_"+k+"_KEY"]||=env[k+"_API_KEY"];}
 const providers=env.AION_D1_ROUTING==="yes"?localProviders(env):[];
 if(typeof env.AI?.run==="function"&&env.AION_EDGE_ZERO_SPEND==="confirmed"&&typeof env.AION_EDGE_MODEL==="string"&&env.AION_EDGE_MODEL.startsWith("@cf/")){
 providers.push(edgeProvider({ai:env.AI,model:env.AION_EDGE_MODEL,hardZeroSpend:true,maxRequests:8}));
 }
 for(const vendor of freeVendors){
 const prefix="AION_"+vendor.toUpperCase();
 if(conflict(env,vendor))continue;
 const old=env.AION_D1_ROUTING==="yes"&&env.AION_GLOBAL_QUOTA_REVIEWED==="yes"&&env[prefix+"_FREE_VERIFIED"]==="true"&&env[prefix+"_ZERO_SPEND"]!=="no";
 const model=env[prefix+"_MODEL"]||(old?legacyModels[vendor]:null);
 if((env[prefix+"_ZERO_SPEND"]==="confirmed"||old)&&(keyless.includes(vendor)||present(env[prefix+"_KEY"]))&&present(model)){
 const p=cloudProvider({vendor,model,key:env[prefix+"_KEY"],freePlanConfirmed:true,publicDataOnly:true,maxRequests:8,fetchImpl,freeModels:env.AION_FREE_MODELS});
 if(p.enabled)providers.push(p);
 }
 }
 for(const vendor of altVendors){
  const prefix="AION_"+vendor.toUpperCase();
  if(env[prefix+"_ZERO_SPEND"]!=="confirmed"||env[prefix+"_COMPATIBILITY"]!=="confirmed"||!present(env[prefix+"_KEY"])||!present(env[prefix+"_MODEL"]))continue;
  const p=alternativeProvider({vendor,model:env[prefix+"_MODEL"],key:env[prefix+"_KEY"],hardZeroSpend:true,compatibilityVerified:true,publicDataOnly:true,maxRequests:8,fetchImpl});
  if(p.enabled)providers.push(p);
 }
 providers.push(...configuredScoutProviders(env,fetchImpl));
 return providers;
}

// Direct evidence reviews use the same verified adapter configuration as the manager,
// with independent per-provider D1 reservations. No manager quorum is needed for one review.
export function agentReviewProviders(env,agent,fetchImpl=fetch){
 const map=new Map();
 if(env.AION_GLOBAL_QUOTA_REVIEWED==="yes")
  for(const p of configuredProviders(env,fetchImpl))map.set(p.id.split(":")[0],p);
 for(const [vendor,model] of [["groq","openai/gpt-oss-120b"],["gemini","gemini-2.5-flash-lite"],["openrouter","openrouter/free"],["zai","glm-4.7-flash"],...["requesty","sealion","ovhcloud","kilo","inferaft","blockrun"].map(v=>[v,env["AION_"+v.toUpperCase()+"_MODEL"]])]){
  const k=vendor.toUpperCase();
  if(present(model)&&!conflict(env,vendor)&&env["AION_"+k+"_ZERO_SPEND"]!=="no"&&(keyless.includes(vendor)||present(env[k+"_API_KEY"]??env["AION_"+k+"_KEY"]))&&env["AION_"+k+"_FREE_VERIFIED"]==="true"){
   const p=cloudProvider({vendor,model:env["AION_"+k+"_MODEL"]||model,key:env[k+"_API_KEY"]??env["AION_"+k+"_KEY"],freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,fetchImpl,freeModels:env.AION_FREE_MODELS});
   if(p.enabled)map.set(vendor,p);
  }
 }
 const model=(env.AION_CF_SPECIALISTS==="true"&&specialists[agent])||env.AION_AI_MODEL||specialists["Crypto Work"];
 if(typeof env.AI?.run==="function"&&env.AION_CF_FREE_VERIFIED==="true"&&typeof model==="string"&&model.startsWith("@cf/"))
  map.set("cloudflare",edgeProvider({ai:env.AI,model,hardZeroSpend:true,maxRequests:1}));
 // Volunteers' machines: fine for proposals on public text, not for the manager's work.
 if(["true","yes"].includes(env.AION_HORDE_ENABLED))map.set("ai_horde",hordeProvider({key:env.HORDE_API_KEY,fetchImpl}));
 return [...map.values()];
}

// Is the credential stored? null: this engine needs none. Never says that the engine answers, and never returns a value.
function keyStored(env,p){
 const n=p.provider,k=n.toUpperCase();
 if(p.infrastructure_type==="local"||researchServices[n]?.keyless||keyless.includes(n)||["cloudflare","ai_horde","aisense"].includes(n))return null;
 return isResearchService(n)?researchCredentialState(env,n).keyPresent:isScout(n)?scoutCredentialState(env,n).keyPresent:present(env[k+"_API_KEY"])||present(env["AION_"+k+"_KEY"]);
}
const costGuard="Workers AI in pausa: protezione costi separati del piano Paid";
// What really stops an engine comes before what merely follows from it.
const first=["Sistema in pausa","Routing D1 disattivato",costGuard,"policy","Secret mancante","Credenziali mancanti","Host mancante","Disabilitato in D1","Quota giornaliera esaurita","Attesa per errore temporaneo","Test reale da completare"];
const mainReason=p=>first.map(x=>x==="policy"?p.policy_block:x).find(x=>x&&p.blocks.includes(x))??p.blocks[0]??null;

// Resolve routes without making a request or returning credentials.
export function readiness(env,rows){
 const manager=new Set(configuredProviders(env).map(p=>p.id.split(":")[0]));
 const agentRoutes=new Set(agentReviewProviders(env,"Crypto Work").filter(p=>p.enabled&&p.zeroCostVerified&&typeof p.complete==="function").map(p=>p.id.split(":")[0]));
 const active=env.AION_D1_ROUTING==="yes"&&env.AION_PAUSED!=="true";
 const peers=rows.filter(p=>p.eligible&&!["diagnostic_pending","diagnostic_failed"].includes(p.status)&&manager.has(p.provider)&&(!isScout(p.provider)||scoutDiagnosticVerified(p))).length;
 const issues=[];
 if(env.AION_SCHEDULER_ENABLED!=="yes")issues.push("Scheduler del manager disattivato");
 if(env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")issues.push("Quota globale da verificare");
 if(peers<2)issues.push("Servono due motori idonei per il manager");
 for(const p of rows){
  const n=p.provider,k=n.toUpperCase(),routes=[],blocks=[];
  const pool=freeVendors.includes(n)&&(keyless.includes(n)||present(env[k+"_API_KEY"]))&&env["AION_"+k+"_FREE_VERIFIED"]==="true";
  if(pool)routes.push("Pool");
  if(n==="aisense")routes.push("Strumenti pubblici");
  if(isResearchService(n)&&researchKey(env,n))routes.push(researchServices[n].diagnosticOnly?"Diagnostica gratuita":"Learning web");
  if(n==="cloudflare"&&typeof env.AI?.run==="function"&&env.AION_CF_FREE_VERIFIED==="true")routes.push("GPU");
  if(agentRoutes.has(n)&&!routes.length)routes.push("Ricerca");
  if(agentRoutes.has(n))routes.push("Studio testo");
  if(manager.has(n)&&!issues.length)routes.push("Manager");
  if(!active)blocks.push(env.AION_PAUSED==="true"?"Sistema in pausa":"Routing D1 disattivato");
  if(!routes.length&&!manager.has(n)){
   const reason=({credentials_missing:"Credenziali mancanti",key_missing:"Credenziali mancanti",binding_missing:"Binding AI mancante",host_missing:"Host mancante",host_unverified:"Host da verificare"})[p.observation];
   if(reason)blocks.push(reason);
  }
  if(p.policy_block)blocks.push(p.policy_block);
  if(freeVendors.includes(n)&&conflict(env,n))blocks.push("Secret alternativi in conflitto");
  if(!p.enabled)blocks.push("Disabilitato in D1");
  if(!p.zero_cost_verified)blocks.push("Gratuità da verificare");
  if(!p.valid_limits)blocks.push("Limiti da verificare");
  if(n==="openrouter"&&!p.fresh)blocks.push("Quota account da aggiornare");
  if(p.cooldown_until> Date.now())blocks.push("Attesa per errore temporaneo");
  if(p.remaining===0&&!p.policy_block)blocks.push("Quota giornaliera esaurita");
  if(p.valid_limits&&p.minute_used>=p.minute_limit)blocks.push("Quota del minuto esaurita");
  if(!routes.length)blocks.push(...(manager.has(n)?issues:["Configurazione incompleta"]));
  const needsTest=["diagnostic_pending","diagnostic_failed"].includes(p.status)||(isScout(n)?!scoutDiagnosticVerified(p):isResearchService(n)?!serviceDiagnosticVerified(p):n==="aisense"&&(p.diagnostic?.status??p.diagnostic_status)!=="verified");
  if(needsTest)blocks.push("Test reale da completare");
  if(isScout(n)&&!scoutKey(env,n)){const s=scoutCredentialState(env,n);blocks.push(!s.keyPresent?"Secret mancante":s.aliasConflict?"Secret alternativi in conflitto":!s.freeConfirmed?"Conferma conto gratuito mancante":"Routing o quota globale da verificare");}
  if(isResearchService(n)&&!researchKey(env,n)){const s=researchCredentialState(env,n);blocks.push(s.aliasConflict?"Secret alternativi in conflitto":s.keyPresent===false?"Secret mancante":researchServices[n].keyless?"Servizio pubblico disabilitato o routing mancante":"Conferma conto gratuito o routing mancante");}
  if(n==="cloudflare"&&env.AION_CLOUDFLARE_PLAN==="paid")blocks.push(costGuard);
  p.ready=active&&p.eligible&&routes.length>0&&!needsTest&&blocks.length===0;
  // Configuration and proven execution are separate facts; eligibility alone is not a successful test.
  p.configured=manager.has(n)||agentRoutes.has(n)||routes.length>0;
  p.tested=Number(p.successful_calls)>0||Number(p.ok)>0||(p.diagnostic?.status??p.diagnostic_status)==="verified";
  p.operational=p.ready&&p.tested&&!(Number(p.failed)>0&&!Number(p.ok));
  const sp=providerSpecialization(n);p.specialization={...sp,primaryLabel:taskLabels[sp.primary],secondaryLabels:sp.secondary.map(x=>taskLabels[x])};
  p.routes=routes;
  p.blocks=blocks;
  p.reason=mainReason(p);
  p.keyPresent=keyStored(env,p);
  p.costGuard=blocks.includes(costGuard);
  p.managerIssues=manager.has(n)?issues:[];
  if(n==="openrouter"&&env.OPENROUTER_API_KEY&&env.AION_OPENROUTER_KEY&&env.OPENROUTER_API_KEY!==env.AION_OPENROUTER_KEY)
   p.managerIssues=["Chiavi OpenRouter diverse tra manager e pool"];
 }
 return {managerIssues:issues,routingActive:active,ready:rows.filter(p=>p.ready).length,successfulToday:rows.filter(p=>p.ok>0).length};
}


