import {auditIssue} from "./work-audit.mjs";
const link=/^https:\/\/github\.com\/([a-z0-9-]+)\/([a-z0-9_.-]+)\/issues\/([1-9]\d{0,14})$/i;
export function original(item){
 const match=String(item?.body??"").slice(0,1200).match(/(?:source url|original issue|original link|lien)[*:\s]*<?(https:\/\/github\.com\/[a-z0-9-]+\/[a-z0-9_.-]+\/issues\/\d+)/i);
 return match&&match[1]!==item.html_url?match[1]:null;
}
export function exclusion(item){
 if(!item||typeof item.title!=="string"||item.pull_request)return "invalid";
 if(/^(closed|completed|expired|cancelled|canceled|paused|filled)$/i.test(item.state??""))return "closed";
 if(/\bbounty proposal\b|\bproposed reward\b|\bi (?:would like to |['’]d like to )?propose\b/i.test(item.title+" "+String(item.body??"").slice(0,330)))return "proposal";
 if(original(item)||/\[bounty\s+\$\d+\].+?#\d+\s+[—-]/i.test(item.title))return "mirror";
 return null;
}
// Follow only plain public GitHub issue references. Never follow arbitrary listing links.
export async function resolvePrimary(results,{fetcher=fetch,now=Date.now,shared=[]}={}){
 const feed=results.find(r=>r.name==="githubissues");
 const report={checked:0,open:0,closed:0,unresolved:0,proposals:0,mirrors:0,cachedClosed:0,closedUrls:[],expired:0,excluded:[]};
 if(!Array.isArray(feed?.data?.items))return report;
 const closed=new Set();
 for(const row of shared){
  const age=now()-Date.parse(row.started_at);
  if(age>=0&&age<3600000&&Array.isArray(row.closedUrls))
   for(const url of row.closedUrls.slice(0,2))closed.add(url);
 }
 const rows=feed.data.items.slice(0,12),seen=new Set(rows.map(x=>x?.html_url)),clean=[];
 for(const item of rows){
  const reason=exclusion(item);
  if(!reason){
   const audit=auditIssue(item,now());
   if(audit.reason==="expired"){report.expired++;report.excluded.push(audit);continue}
   clean.push(item);continue
  }
  if(reason==="proposal")report.proposals++;
  if(reason!=="mirror")continue;
  report.mirrors++;
  const url=original(item),m=url?.match(link);
  if(!m||m[2]==="."||m[2]===".."||seen.has(url)||report.checked>=2||feed.retryAt>now())continue;
  seen.add(url);
  if(closed.has(url)){report.cachedClosed++;continue}
  report.checked++;
  try{
   const r=await fetcher("https://api.github.com/repos/"+m[1]+"/"+m[2]+"/issues/"+m[3],{redirect:"manual",headers:{Accept:"application/vnd.github+json","User-Agent":"AION-Control"},signal:AbortSignal.timeout(4500)});
   if(r.status===429||r.status===403){feed.retryAt=retryDeadline(r,now())??now()+3600000;report.unresolved++;continue}
   if(!r.ok)throw Error("unavailable");
   const x=await r.json();
   if(x.html_url!==url||!Number.isSafeInteger(x.id)||x.pull_request)throw Error("wrong issue");
   if(x.state==="closed"){report.closed++;report.closedUrls.push(url);continue}
   if(x.state!=="open"||exclusion(x))throw Error("unconfirmed");
   const audit=auditIssue(x,now());
   if(audit.reason==="expired"){report.expired++;report.excluded.push(audit);continue}
   clean.push(x);report.open++;
  }catch{report.unresolved++}
 }
 feed.data={...feed.data,items:clean};
 return report;
}
import {retryDeadline} from "./source-cooldown.mjs";
