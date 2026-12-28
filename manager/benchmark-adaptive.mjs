// Pure estimates from recorded observations, not a production routing policy.
export function capabilityEstimate(rows,dimension,now=Date.now()){
 const halfLife=7*86400000;
 let weight=0,total=0,count=0;
 for(const r of rows){
  if(r.dimension!==dimension||!Number.isFinite(r.score)||r.score<0||r.score>100||!Number.isFinite(r.observed_at)||r.observed_at<0||r.observed_at>now)continue;
  const w=2**(-(now-r.observed_at)/halfLife);
  if(w<1/64)continue;
  weight+=w;total+=w*r.score;count++;
 }
 if(!count)return null;
 // Neutral prior prevents a single easy success from dominating.
 return {score:Math.round((total+100)/(weight+2)*100)/100,samples:count,effectiveSamples:Math.round(weight*100)/100};
}
export function rankCapability(candidates,dimension,now=Date.now()){
 return candidates.filter(c=>c.eligible===true&&Number.isFinite(c.remaining)&&c.remaining>0)
 .map(c=>({provider:c.provider,model:c.model,estimate:capabilityEstimate(c.observations??[],dimension,now)}))
 .filter(c=>c.estimate!==null)
 .sort((a,b)=>b.estimate.score-a.estimate.score||b.estimate.effectiveSamples-a.estimate.effectiveSamples||a.provider.localeCompare(b.provider)||a.model.localeCompare(b.model));
}
