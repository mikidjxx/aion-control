// Enable only after confirming the account is free-only, no billing and permitted use.
const providers=[
 {id:"groq",key:"GROQ_API_KEY",url:"https://api.groq.com/openai/v1/chat/completions",model:"openai/gpt-oss-20b",cap:24},
 {id:"gemini",key:"GEMINI_API_KEY",url:"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",model:"gemini-2.5-flash-lite",cap:24},
 {id:"openrouter",key:"OPENROUTER_API_KEY",url:"https://openrouter.ai/api/v1/chat/completions",model:"openrouter/free",cap:24}
];
export async function poolReason(env,agent,results,slot){
 const day=new Date().toISOString().slice(0,10);
 const prompt=JSON.stringify({agent,sources:results.slice(0,10).map(r=>({name:r.name,available:!!r.data}))});
 const ordered=providers.map((_,i)=>providers[(i+Math.floor(slot/5))%providers.length]);
 for(const p of ordered){
 if(env["AION_"+p.id.toUpperCase()+"_FREE_VERIFIED"]!=="true"||!env[p.key])continue;
 const hour=new Date().toISOString().slice(0,13),id="pool:"+p.id+":"+hour;
 const count=await env.DB.prepare("SELECT COUNT(*) AS n FROM agent_runs WHERE id LIKE ?").bind("pool:"+p.id+":"+day+"%").first();
 if(count.n>=p.cap)continue;
 const now=new Date().toISOString();
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"Free Pool",now,"running","{}").run();
 if(!lock.meta.changes)continue;
 let outcome;
 let model=p.model;
 try{
 if(p.id==="openrouter"){const latest=await env.DB.prepare("SELECT summary FROM agent_runs WHERE agent=? AND status=? ORDER BY started_at DESC LIMIT 1").bind("Resource Manager","research_complete").first();const inventory=JSON.parse(latest?.summary??"{}").resources?.find(x=>x.name==="OpenRouter")?.models??[];const candidates=inventory.filter(x=>typeof x.id==="string"&&x.id.endsWith(":free")&&(!x.expiration||Date.parse(x.expiration)>Date.now()+86400000));const preferred=candidates.filter(x=>/gemma|liquid|nemotron/.test(x.id));const list=preferred.length?preferred:candidates;if(list.length)model=list[Math.floor(Date.now()/3600000)%list.length].id;}
 const r=await fetch(p.url,{method:"POST",redirect:"manual",signal:AbortSignal.timeout(12000),headers:{Authorization:"Bearer "+env[p.key],"Content-Type":"application/json"},body:JSON.stringify({model,max_tokens:768,messages:[{role:"system",content:"Suggest one factual next step using public sources only. Advice only, no authorization, no payment claims."},{role:"user",content:prompt}]})});
 if(!r.ok)throw Error("HTTP "+r.status);
 const d=await r.json();const advice=d.choices?.[0]?.message?.content;
 if(typeof advice!=="string"||!advice.trim())throw Error("empty advice; finish="+String(d.choices?.[0]?.finish_reason??"unknown")+"; API error="+String(d.error?.code??"none"));
 outcome={status:"advice",provider:p.id,model,advice:advice.slice(0,1500),authorizedAction:false};
 }catch(e){outcome={status:"unavailable",provider:p.id,model,error:String(e.message).slice(0,120)}}
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),outcome.status,JSON.stringify(outcome),id).run();
 if(outcome.status==="advice")return outcome;
 // One external attempt per cycle to bound latency and traffic.
 return outcome;
 }
 return {status:"local_fallback",authorizedAction:false};
}
