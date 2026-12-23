export async function freeReason(env,agent,results,slot){
 if(env.AION_OPENROUTER_ENABLED!=="true"||!env.OPENROUTER_API_KEY)return {status:"disabled"};
 const day=new Date().toISOString().slice(0,10);
 // At most one request per hour across all agents; durable deduplication.
 const hour=new Date().toISOString().slice(0,13),id="free-router:"+hour;
 const now=new Date().toISOString();
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"Free Reasoner",now,"running",day).run();
 if(!lock.meta.changes)return {status:"quota_reserved"};
 let outcome;
 try{
 const input=results.map(r=>({source:r.name,available:!!r.data})).slice(0,12);
 const response=await fetch("https://openrouter.ai/api/v1/chat/completions",{method:"POST",redirect:"manual",signal:AbortSignal.timeout(20000),headers:{Authorization:"Bearer "+env.OPENROUTER_API_KEY,"Content-Type":"application/json"},body:JSON.stringify({model:"openrouter/free",max_tokens:300,messages:[{role:"system",content:"Suggest one factual, legitimate, zero-cost next step for this agent. Advice only; never authorize external actions or claim earnings."},{role:"user",content:JSON.stringify({agent,sources:input})}]})});
 if(!response.ok)throw Error("HTTP "+response.status);
 const data=await response.json();
 outcome={status:"advice",model:data.model,advice:String(data.choices?.[0]?.message?.content??"").slice(0,2000),authorizedAction:false};
 }catch(e){outcome={status:"unavailable",error:String(e.message).slice(0,120)}}
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),outcome.status,JSON.stringify(outcome),id).run();
 return outcome;
}
