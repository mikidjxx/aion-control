export async function runFleetWindow(env,time,tick,{now=Date.now,maxRounds=3,budgetMs=300000}={}){
 const deadline=time+budgetMs, id="fleet-window-"+Math.floor(time/300000);
 const claim=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"Fleet Window",new Date(now()).toISOString(),"running","{}").run();
 if(!claim.meta.changes)return {status:"duplicate"};
 const rounds=[];
 try{
 for(let round=0;round<maxRounds&&now()<deadline-120000;round++){
 const batch=await Promise.allSettled(Array.from({length:5},(_,agentIndex)=>tick({...env,AION_SERIAL_SCAN:"true",AION_SILICON_SUBMIT:"false"},time,{agentIndex,round,runKey:"fleet-"+agentIndex+"-"+round})));
 rounds.push(batch.map(x=>x.status));
 await env.DB.prepare("UPDATE agent_runs SET summary=? WHERE id=?").bind(JSON.stringify({rounds,deadline}),id).run();
 if(batch.every(x=>x.status==="rejected"))break;
 }
 return {rounds,deadline};
 }finally{await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date(now()).toISOString(),rounds.length?"window_finished":"window_skipped",JSON.stringify({rounds,deadline}),id).run();}
}
