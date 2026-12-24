// What the checks themselves teach the agents: which searches, lists and sites led to usable pools, and what stops
// the others. Only counts of finished checks, no model. The register forgets rejected pages after three days, so a
// site or a list that was put aside gets another chance by itself.
const LEARNING_SCHEMA="CREATE TABLE IF NOT EXISTS pool_learning(id INTEGER PRIMARY KEY CHECK(id=1),updated_at INTEGER NOT NULL,body TEXT NOT NULL)";
export const EMPTY=Object.freeze({judged:0,good:0,sites:[],tired:[],queries:[],obstacles:[]});
const host=url=>new URL(url).hostname.replace(/^www\./,"");
// Pages of different owners live here: one of them says nothing about the others.
const shared=new Set(["github.com","medium.com","reddit.com","sites.google.com","x.com","youtube.com"]);
// These say that a page could not be judged, or repeat an earlier lesson.
const silent=["source_gone","your_choice","known_site"];
export function outcomesFrom(rows){
 const sites=new Map(),origins=new Map(),stops=new Map(),total={judged:0,good:0};
 const add=(map,key,good,why)=>{const x=map.get(key)??map.set(key,{judged:0,good:0,why:new Map()}).get(key);x.judged++;if(good)x.good++;for(const r of why)x.why.set(r,(x.why.get(r)??0)+1)};
 const top=map=>[...map].sort((a,b)=>b[1]-a[1])[0]?.[0]??null;
 for(const r of rows){
  const reasons=JSON.parse(r.reasons),done=r.choice==="done",discarded=!done&&(r.choice!=null||r.next_check_at>=9e15);
  if(!["candidate","needs_human","rejected"].includes(r.verdict)||reasons.some(x=>silent.includes(x)))continue;
  const good=done||!discarded&&r.verdict!=="rejected",why=good?[]:discarded?["your_choice"]:reasons;
  total.judged++;if(good)total.good++;
  for(const x of why)stops.set(x,(stops.get(x)??0)+1);
  if(!shared.has(host(r.url)))add(sites,host(r.url),good,why);
  if(r.origin)add(origins,r.origin,good,why);
 }
 const by=[...origins].map(([origin,x])=>({origin,judged:x.judged,good:x.good,why:top(x.why)})),isList=x=>x.origin.startsWith("https://");
 return {...total,
  sites:[...sites].filter(([,x])=>x.judged>=3&&!x.good).map(([site])=>site).slice(0,200),
  tired:by.filter(x=>isList(x)&&x.judged>=8&&!x.good).map(x=>x.origin),
  queries:by.filter(x=>!isList(x)).sort((a,b)=>b.good/b.judged-a.good/a.judged||b.judged-a.judged).slice(0,60).map(({origin,...x})=>({query:origin,...x})),
  obstacles:[...stops].sort((a,b)=>b[1]-a[1]).slice(0,5).map(([reason,count])=>({reason,count}))};
}
export async function readOutcomes(db){
 try{const r=await db.prepare("SELECT updated_at,body FROM pool_learning WHERE id=1").first();return r?{...EMPTY,...JSON.parse(r.body),updatedAt:r.updated_at}:EMPTY}
 catch{return EMPTY} // Nothing has been learned yet.
}
// Counting reads the whole register, so it happens every 15 minutes and the result is kept in one row.
export async function outcomes(db,now){
 const kept=await readOutcomes(db);
 if(now-kept.updatedAt<15*60000)return kept;
 await db.prepare(LEARNING_SCHEMA).run();
 const rows=(await db.prepare("SELECT url,origin,verdict,reasons,choice,next_check_at FROM pool_candidates WHERE verdict IN ('candidate','needs_human','rejected')").all()).results??[];
 const fresh=outcomesFrom(rows);
 await db.prepare("INSERT INTO pool_learning(id,updated_at,body) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET updated_at=excluded.updated_at,body=excluded.body").bind(now,JSON.stringify(fresh)).run();
 return {...fresh,updatedAt:now};
}
export const knownSite=(learned,url)=>learned.sites.includes(host(url));
