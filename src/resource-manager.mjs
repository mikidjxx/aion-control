import {discoverTools,quantumDiagnostic,technologyRoadmap} from "./technology-registry.mjs";
// Read-only resource monitor; no account creation, paid fallback or quota bypass.
export async function monitorResources(env){
 const now=new Date().toISOString(),id="resources:"+now.slice(0,13);
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"Resource Manager",now,"running","{}").run();
 if(!lock.meta.changes)return {status:"already_checked"};
 const resources=[{name:"Local policy",status:"available",cost:"no API fee"},{name:"Groq",status:"requires_free_plan_verification"},{name:"Gemini",status:"requires_free_plan_verification"},{name:"Mistral",status:"requires_free_plan_verification"},{name:"AI Horde",status:"requires_endpoint_verification"},{name:"Ollama",status:"requires_local_host"},{name:"Agent Zero",status:"requires_local_host"},{name:"Agentor",status:"requires_local_host"}];
 try{
 const r=await fetch("https://openrouter.ai/api/v1/models",{redirect:"manual",signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw Error("HTTP "+r.status);
 const d=await r.json();const models=(d.data??[]).filter(m=>typeof m.id==="string"&&m.id.endsWith(":free")&&Number(m.pricing?.prompt)===0&&Number(m.pricing?.completion)===0).map(m=>({id:m.id,expiration:m.expiration_date??null})).slice(0,100);
 const entry={name:"OpenRouter",status:env.OPENROUTER_API_KEY?"configured":"key_missing",models,quota:null};
 resources.push(entry);
 if(env.OPENROUTER_API_KEY){const q=await fetch("https://openrouter.ai/api/v1/key",{headers:{Authorization:"Bearer "+env.OPENROUTER_API_KEY},redirect:"manual",signal:AbortSignal.timeout(8000)});if(q.ok){const v=await q.json();entry.quota=v.data?.free_model_daily_requests??null;}}
 }catch(e){resources.push({name:"OpenRouter probe",status:"unavailable",error:String(e.message).slice(0,120)})}
 resources.push(await discoverTools(Math.floor(Date.now()/3600000)),quantumDiagnostic(),...technologyRoadmap);
 const result={resources,checkedAt:now,paidFallback:false};
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),"research_complete",JSON.stringify(result),id).run();
 return result;
}
