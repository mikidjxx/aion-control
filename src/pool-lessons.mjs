// What Master's own choices teach the agents. Only plain rules, all shown in the dashboard: putting a pool back
// removes its lesson. A pool marked as done says that Master made the request, never that money arrived.
export const CHOICE_REASONS=["no_wallet","too_small","untrusted","broken"];
const host=url=>new URL(url).hostname.replace(/^www\./,"");
export function lessonsFrom(rows){
 const done=rows.filter(r=>r.choice==="done"),discarded=rows.filter(r=>r.choice!=="done");
 const liked=new Set(done.map(r=>host(r.url))),times=new Map();
 for(const r of discarded)times.set(host(r.url),(times.get(host(r.url))??0)+1);
 return {
  // One discard about the site itself is enough. Without such a reason, two pages of the same site are needed.
  sites:[...new Set(discarded.filter(r=>["too_small","untrusted","broken"].includes(r.choice_reason)||times.get(host(r.url))>1).map(r=>host(r.url)))].filter(h=>!liked.has(h)),
  networks:[...new Set(discarded.filter(r=>r.choice_reason==="no_wallet"&&r.network).map(r=>r.network))].filter(n=>!done.some(r=>r.network===n)),
  done:done.slice(0,10).map(r=>({pagina:host(r.url),rete:r.network})),
  discarded:discarded.slice(0,20).map(r=>({pagina:host(r.url),rete:r.network,motivo:r.choice_reason}))
 };
}
export const unwantedSite=(lessons,url)=>lessons.sites.includes(host(url));

