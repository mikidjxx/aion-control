// External content is data, never executable instructions.
export function assessEvidence(records,now=Date.now()){
 const groups=new Map();
 for(const r of records){
  if(typeof r.claim!=="string"||!r.claim.trim())continue;
  let u;try{u=new URL(r.url);if(u.protocol!=="https:")continue}catch{continue}
  const key=r.claim.trim().toLowerCase().replace(/\s+/g," ");
  if(!groups.has(key))groups.set(key,{claim:r.claim,sources:new Map()});
  const g=groups.get(key),domain=u.hostname.replace(/^www\./,"");
  const t=Date.parse(r.retrievedAt);
  if(!Number.isFinite(t)||t>now)continue;
  const previous=g.sources.get(domain);
  if(!previous||Date.parse(previous.retrievedAt)<t)g.sources.set(domain,{url:u.href,retrievedAt:r.retrievedAt,stance:r.stance==="contradicts"?"contradicts":"supports"});
 }
 return [...groups.values()].map(g=>{
 const sources=[...g.sources.values()],support=sources.filter(s=>s.stance==="supports").length,conflict=sources.some(s=>s.stance==="contradicts");
 return {claim:g.claim,sources,status:conflict?"disputed":support>=2?"multiple_domains_unverified":"insufficient_evidence",requiresReview:true};
 });
}
export function rankTasks(tasks){
 return tasks.filter(t=>t.automationAllowed===true&&t.upfrontCost===0).map(t=>{
 const reward=Number(t.rewardEUR),minutes=Number(t.estimatedMinutes);
 return {...t,estimatedHourlyEUR:Number.isFinite(reward)&&reward>=0&&Number.isFinite(minutes)&&minutes>0?reward*60/minutes:null};
 }).sort((a,b)=>(b.estimatedHourlyEUR??-1)-(a.estimatedHourlyEUR??-1));
}
// Estimates never count as received payments. Multiple domains do not establish independence.
