export function learn(queries,history=[],slot=0,now=Date.now(),explore=1.5){
 const arms=[...new Set(queries.filter(q=>typeof q==="string"&&q.trim()))];if(!arms.length)return null;
 const stats=new Map(arms.map(q=>[q,{trials:0,reward:0,failures:0,weight:0,evidence:0,newLeads:0}]));
 for(const row of history.slice(0,100)){
  let s;try{s=JSON.parse(row.summary)}catch{continue}
  const a=stats.get(s?.targetedQuery);if(!a||row.status==="paused"||row.status==="running")continue;
  const when=Date.parse(row.finished_at??row.started_at),w=Number.isFinite(when)?Math.pow(.5,Math.max(0,now-when)/(7*86400000)):1;
  const leads=Math.max(0,Number(s.publicLeads?.inserted)||0)+Math.max(0,Number(s.revenue?.inserted)||0)+Math.max(0,Number(s.learningFeedback?.newLeads)||0);
  const amount=Math.max(0,Number(s.optional?.learning?.feedback?.rewardEvidenceMentions)||0);
  const sourceRows=Array.isArray(s.sources)?s.sources:[], ok=sourceRows.filter(x=>x.ok).length, reliability=sourceRows.length?ok/sourceRows.length:0;
  a.trials++;a.weight+=w;a.newLeads+=leads;a.evidence+=amount;if(!ok)a.failures++;
  // Count genuinely new leads, reward evidence mentions and source response separately.
  // Never treat any of them as income or eligibility.
  const quality=.50*Math.min(1,leads/3)+.30*Math.min(1,amount/3)+.20*reliability;
  a.reward+=w*quality;
 }
 const total=[...stats.values()].reduce((n,a)=>n+a.trials,0);
 const ranking=arms.map(query=>{const a=stats.get(query);return {query,...a,score:a.trials?a.reward/Math.max(.0001,a.weight)+Math.sqrt(explore*Math.log(total+1)/a.trials):Number.MAX_SAFE_INTEGER}}).sort((a,b)=>b.score-a.score);
 const untried=ranking.filter(x=>!x.trials);
 const selected=untried.length?untried[((Math.floor(slot/5)%untried.length)+untried.length)%untried.length]:ranking[0];
 return {query:selected.query,ranking,observations:total,metric:"recency_weighted_discovery_evidence_and_reliability",reason:selected.trials===0?"explore_untried_query":"balance_observed_yield_and_uncertainty",profitLearning:false,spendAuthorized:false};
}
export function anomalies(history=[]){return history.slice(0,20).flatMap(r=>{let s;try{s=JSON.parse(r.summary)}catch{return [{agent:r.agent,reason:"unstructured_run_summary"}]}return (s.sources??[]).filter(x=>!x.ok).map(x=>({source:x.source,reason:String(x.error??"unavailable").slice(0,160)}))}).slice(0,30)}
