export function evidenceCandidates(results){
 const out=[];
 for(const r of results){
 if(!r.data||!["githubissues","Silicon Wage","AgentPay"].includes(r.name))continue;
 const rows=Array.isArray(r.data)?r.data:r.data.items??r.data.jobs??r.data.tasks??r.data.data;
 if(!Array.isArray(rows))continue;
 for(const x of rows.slice(0,12)){
 if(!x||typeof x.title!=="string")continue;
 const excerpt=String(x.body??x.description??x.instructions??"").slice(0,1800);
 if(!excerpt)continue;
 const url=String(x.html_url??x.url??r.url??"");
 if(!url.startsWith("https://"))continue;
 out.push({source:r.name,id:String(x.id??x.number??url).slice(0,200),title:x.title.slice(0,200),url,excerpt});
 }
 }
 return out.sort((a,b)=>Number(/reward|bounty|payment|USDC|USD|compensation/i.test(b.excerpt))-Number(/reward|bounty|payment|USDC|USD|compensation/i.test(a.excerpt))).slice(0,4);
}
export function reviewEvidence(results){
 const candidates=evidenceCandidates(results);
 return {status:candidates.length?"review_required":"no_task_details",candidates:candidates.map(({excerpt,...x})=>({...x,rewardMention:/reward|bounty|payment|USDC|USD|compensation/i.test(excerpt),automationMention:/automation|AI agent|machine respondent/i.test(excerpt),evidenceExcerpt:excerpt.slice(0,400),eligible:false})),submitted:0,credited:false};
}
