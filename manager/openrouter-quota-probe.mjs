// Read-only account probe; never return secrets or raw account data.
export async function probeOpenRouter(env,fetcher=fetch){
 const key=env.OPENROUTER_API_KEY||env.AION_OPENROUTER_KEY;
 if(!key)return {status:"key_missing"};
 try{
 const r=await fetcher("https://openrouter.ai/api/v1/key",{headers:{Authorization:"Bearer "+key},redirect:"error",signal:AbortSignal.timeout(8000)});
 if(!r.ok)return {status:"unavailable",http:r.status};
 const d=(await r.json()).data?.free_model_daily_requests;
 if(!d||!["used","limit","remaining"].every(k=>Number.isSafeInteger(d[k])&&d[k]>=0)||d.remaining>d.limit)return {status:"unverified"};
 return {status:"observed",used:d.used,limit:d.limit,remaining:d.remaining};
 }catch{return {status:"unavailable"}}
}
