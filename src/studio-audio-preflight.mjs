// Read-only audio diagnostics. Never submit audio or authorize spending.
const specs=Object.freeze({
 deepgram:{binding:"DEEPGRAM_API_KEY",url:"https://api.deepgram.com/v1/projects",prefix:"Token "},
 assemblyai:{binding:"ASSEMBLYAI_API_KEY",url:"https://api.assemblyai.com/v2/transcript?limit=1",prefix:""}
});
export function audioProbeAvailable(env,name){
 const s=specs[name],k=s&&env[s.binding];
 return Object.hasOwn(specs,name)&&typeof k==="string"&&k.length>0&&k.length<=2048&&!/\s/.test(k)&&env.AION_PAUSED!=="true"&&env.AION_DIAGNOSTICS_ENABLED!=="false";
}
export async function audioProbe(env,name,fetcher=fetch){
 if(!audioProbeAvailable(env,name))throw Error("account_not_configured");
 const s=specs[name],r=await fetcher(s.url,{method:"GET",redirect:"error",signal:AbortSignal.timeout(12000),headers:{Authorization:s.prefix+env[s.binding],Accept:"application/json"}});
 if(!r.ok){await r.body?.cancel();throw Error("account_http_"+r.status)}
 // Do not retrieve, retain or expose transcript or project data.
 await r.body?.cancel();
 return name+"_authenticated_free_credit_unverified";
}
