// Share real provider rate limits across agents and endpoint aliases.
export const sourceGroup=name=>["github","githubissues"].includes(name)?"github-search":name;
export function retryDeadline(response,now=Date.now()){
 const header=response.headers.get("Retry-After"), reset=response.headers.get("X-RateLimit-Reset");
 const quota=response.status===429 || (response.status===403&&(header!==null||response.headers.get("X-RateLimit-Remaining")==="0"));
 if(!quota)return null;
 const retry=header===null?NaN:/^\d+$/.test(header)?now+Number(header)*1000:Date.parse(header);
 const resetAt=reset===null?NaN:Number(reset)*1000;
 const candidates=[retry,resetAt].filter(x=>Number.isFinite(x)&&x>now);
 return Math.max(now+5*60000,...(candidates.length?candidates:[now+60*60000]));
}
export function collectCooldowns(rows,now=Date.now()){
 const active={};
 for(const row of rows){
  let summary={};try{summary=(typeof row.summary==="string"?JSON.parse(row.summary):row.summary)??{}}catch{}
  for(const s of Array.isArray(row.sources??summary.sources)?(row.sources??summary.sources):[]){
   if(typeof s?.source!=="string"||!Number.isFinite(s.retryAt)||s.retryAt<=now)continue;
   const group=sourceGroup(s.source);
   active[group]=Math.max(active[group]??0,s.retryAt);
  }
 }
 return active;
}
