// Opt-in bounded read-only fleet window. Existing per-provider quotas remain in force.
export async function runFleetWindow(env,time,tick,{now=Date.now,maxRounds=3,budgetMs=300000}={}){
 const deadline=time+budgetMs,slot=Math.floor(time/300000);
 const results=[];
 for(let round=0;round<maxRounds&&now()<deadline-90000;round++){
  const batch=await Promise.allSettled(Array.from({length:5},(_,agentIndex)=>tick(env,time,{agentIndex,runKey:"fleet-"+agentIndex+"-"+round})));
  results.push(batch.map(x=>x.status));
  // Do not spin or manufacture activity after all useful work is exhausted.
  if(batch.every(x=>x.status==="rejected"))break;
 }
 return {slot,rounds:results.length,results,deadline};
}
