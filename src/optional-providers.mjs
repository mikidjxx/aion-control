// Opt-in only. Configure free-only accounts before enabling; no automatic paid fallback.
export async function groqAnalysis(env,messages){
 if(env.AION_GROQ_ENABLED!=="true"||!env.GROQ_API_KEY)return {status:"disabled"};
 const r=await fetch("https://api.groq.com/openai/v1/chat/completions",{method:"POST",headers:{Authorization:"Bearer "+env.GROQ_API_KEY,"Content-Type":"application/json"},body:JSON.stringify({model:env.GROQ_MODEL||"openai/gpt-oss-20b",messages,max_completion_tokens:350}),redirect:"error",signal:AbortSignal.timeout(15000)});
 if(!r.ok)return {status:"error",http:r.status};
 const d=await r.json();return {status:"analyzed",provider:"groq",report:String(d.choices?.[0]?.message?.content??"").slice(0,4000)};
}
export async function quantumSample(env){
 if(env.AION_QUANTUM_ENABLED!=="true"||!env.ANU_API_KEY)return {status:"disabled"};
 const r=await fetch("https://api.quantumnumbers.anu.edu.au?length=8&type=uint16",{headers:{"x-api-key":env.ANU_API_KEY},redirect:"error",signal:AbortSignal.timeout(10000)});
 if(!r.ok)return {status:"error",http:r.status};
 const d=await r.json();return {status:"sampled",provider:"ANU QRNG",data:d.data,classification:"experimental_randomness_not_compute_or_income"};
}
