// Routing uses observed outcomes, not provider marketing claims.
export function route(providers,task,history=[]){
 return providers.filter(p=>p.enabled===true&&p.zeroCostVerified===true&&Array.isArray(p.capabilities)&&p.capabilities.includes(task.capability)&&!(p.cooldownUntil>Date.now())).map(p=>{
 const rows=history.filter(h=>h.provider===p.id&&h.capability===task.capability&&typeof h.success==="boolean");
 const successes=rows.filter(h=>h.success).length;
 const reliability=(successes+2)/(rows.length+4);
 const latencies=rows.map(h=>h.latencyMs).filter(x=>Number.isFinite(x)&&x>=0);
 const latency=latencies.length?latencies.reduce((a,b)=>a+b,0)/latencies.length:10000;
 return {...p,score:reliability/(1+latency/30000),samples:rows.length};
 }).sort((a,b)=>b.score-a.score||a.id.localeCompare(b.id));
}
