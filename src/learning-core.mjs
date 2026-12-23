export function learn(queries,history=[],slot=0){
 const arms=[...new Set(queries.filter(q=>typeof q==="string"&&q.length))];if(!arms.length)return null;
 const stats=Object.fromEntries(arms.map(q=>[q,{trials:0,reward:0,failures:0}]));
 for(const row of history.slice(0,100)){let s;try{s=JSON.parse(row.summary)}catch{continue}const a=stats[s.targetedQuery];if(!a)continue;a.trials++;const leads=Math.max(0,Number(s.publicLeads?.inserted)||0)+Math.max(0,Number(s.revenue?.inserted)||0);const sources=s.sources??[];const ok=sources.filter(x=>x.ok).length;if(!ok)a.failures++;a.reward+=Math.min(1,leads/5)*(sources.length?ok/sources.length:0);}
 const total=Object.values(stats).reduce((n,a)=>n+a.trials,0);
 const ranking=arms.map(query=>{const a=stats[query];return {query,...a,score:a.trials?a.reward/a.trials+Math.sqrt(2*Math.log(total+1)/a.trials):Number.MAX_SAFE_INTEGER}}).sort((a,b)=>b.score-a.score);
 const selected=ranking[0];return {query:selected.query,ranking,observations:total,metric:"bounded_new_lead_yield",reason:selected.trials===0?"explore_untried_query":"balance_observed_yield_and_uncertainty",profitLearning:false,spendAuthorized:false};
}
export function anomalies(history=[]){return history.slice(0,20).flatMap(r=>{let s;try{s=JSON.parse(r.summary)}catch{return [{agent:r.agent,reason:"unstructured_run_summary"}]}return (s.sources??[]).filter(x=>!x.ok).map(x=>({source:x.source,reason:String(x.error??"unavailable").slice(0,160)}))}).slice(0,30)}
