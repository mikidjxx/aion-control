// These signals only prioritize human review. They never authorize a submission.
export function signals(text){
 const rewardMention=/\b(reward|bounty|payment|USDC|USD|EUR|compensation)\b/i.test(text);
 const amountMention=/(?:\b[1-9]\d*(?:[.,]\d+)?|\b0[.,]\d*[1-9]\d*)\s*(?:USD[CT]?|EUR)\b|\$\s*[1-9]\d*/i.test(text);
 const automationMention=/automation|AI agents?|machine respondents?/i.test(text);
 const explicitPermission=/\b(?:automation|AI agents?|automated submissions?)\s+(?:(?:are|is)\s+)?(?:allowed|permitted|welcome|accepted)\b/i.test(text);
 const conflict=/\b(?:no (?:bots?|automation|AI|payment|reward)|manual submissions only|automated submissions (?:are )?(?:prohibited|not allowed)|requires? (?:a )?deposit|no automated submissions|only humans|not open to (?:bots?|AI agents?)|humans? only|unpaid|testnet|sepolia|deposit required|(?:automation|AI agents?|bots?)\s+(?:(?:are|is)\s+)?(?:not allowed|not permitted|prohibited|forbidden))\b/i.test(text);
 const priority=conflict?-1:Number(rewardMention)+2*Number(amountMention)+2*Number(explicitPermission);
 return {priority,rewardMention,amountMention,automationMention,explicitPermission,conflict};
}
function shortlist(results){
 const unique=new Map();
 for(const r of results){
  if(!r.data||!["githubissues","Silicon Wage","AgentPay"].includes(r.name))continue;
  const rows=Array.isArray(r.data)?r.data:r.data.items??r.data.jobs??r.data.tasks??r.data.data;
  if(!Array.isArray(rows))continue;
  for(const x of rows.slice(0,12)){
   if(typeof x?.title!=="string"||/^(closed|expired|filled|cancelled|canceled|paused|completed)$/i.test(x.status??x.state??""))continue;
   const excerpt=String(x.body??x.description??x.instructions??"").slice(0,1800).trim();
   if(!excerpt)continue;
   let url;
   try{const u=new URL(x.html_url??x.url??r.url);if(u.protocol!=="https:"||u.username||u.password)continue;url=u.href}catch{continue}
   const title=x.title.slice(0,200),id=String(x.id??x.number??x.url??x.html_url??title).slice(0,200);
   const item={source:r.name,id,title,url,excerpt,...signals(title+" "+excerpt)};
   const key=JSON.stringify([r.name,id]),old=unique.get(key);
   if(!old||item.conflict||(!old.conflict&&item.priority>old.priority))unique.set(key,item);
  }
 }
 const all=[...unique.values()];
 return {reviewed:all.length,conflicts:all.filter(x=>x.conflict).length,candidates:all.filter(x=>!x.conflict).sort((a,b)=>b.priority-a.priority).slice(0,4)};
}
export function evidenceCandidates(results){return shortlist(results).candidates}
export function reviewEvidence(results){
 const {reviewed,conflicts,candidates}=shortlist(results);
 return {status:candidates.length?"review_required":"no_task_details",reviewed,conflicts,candidates:candidates.map(({excerpt,...x})=>({...x,evidenceExcerpt:excerpt.slice(0,400),eligible:false})),submitted:0,credited:false};
}
