// Skills the agents learn from verified outcomes and share. A skill is a plain rule with its evidence, never code.
// Three kinds: a search that found workable offers (one agent's find, given to all), a search that only found
// rejected posts, a GitHub repository that only publishes rejected posts.
// Every kind has to predict the outcomes that came after its own evidence before it is applied.
export const SKILLS_SCHEMA=`CREATE TABLE IF NOT EXISTS agent_skills(
 id TEXT PRIMARY KEY,kind TEXT NOT NULL CHECK(kind IN ('good_search','weak_search','avoid_repo')),subject TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('trial','active','retired')),version INTEGER NOT NULL,author TEXT NOT NULL,
 samples INTEGER NOT NULL,good INTEGER NOT NULL,last_evidence INTEGER NOT NULL,uses INTEGER NOT NULL DEFAULT 0,
 used_by TEXT NOT NULL DEFAULT '[]',history TEXT NOT NULL DEFAULT '[]',created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`;
const hour=3600000,day=24*hour,fresh=14*day;
const least={good_search:2,weak_search:4,avoid_repo:3};
const NOTHING={good:[],weak:new Set(),avoid:new Set()};
// Left out: outcomes that change with time, and Master's own choices, which Master can undo.
const passing=new Set(["closed","expired","assigned","rate_limited","your_choice","your_repo"]);
export const repoOf=url=>/^https:\/\/github\.com\/([\w.-]+\/[\w.-]+)\//.exec(url??"")?.[1].toLowerCase()??null;
const list=s=>{try{const v=JSON.parse(s);return Array.isArray(v)?v:[]}catch{return []}};
// Reviewed finds, oldest first, with the search that brought them.
const outcomes=`SELECT o.agent,o.source_url,r.verdict,r.reasons,CAST(strftime('%s',o.created_at) AS INTEGER)*1000 at,
 (SELECT CASE WHEN json_valid(a.summary) THEN json_extract(a.summary,'$.targetedQuery') END FROM agent_runs a
  WHERE a.agent=o.agent AND a.started_at BETWEEN strftime('%Y-%m-%dT%H:%M:%fZ',o.created_at,'-5 minutes') AND strftime('%Y-%m-%dT%H:%M:%fZ',o.created_at,'+1 second')
  AND a.id LIKE 'cron-%' AND a.id NOT LIKE '%-pools-%' ORDER BY a.started_at DESC LIMIT 1) query
 FROM opportunities o JOIN opportunity_reviews r ON r.opportunity_id=o.id
 WHERE o.id LIKE 'github-issue:%' AND o.created_at>=? AND r.verdict<>'unverified' ORDER BY o.created_at DESC,o.id LIMIT 400`;
export function findSkills(rows,now=Date.now()){
 const groups=new Map(),tests=Object.fromEntries(Object.keys(least).map(k=>[k,{right:0,made:0}]));
 for(const r of rows){
  if(list(r.reasons).some(x=>passing.has(x)))continue;
  const good=r.verdict==="eligible"||r.verdict==="needs_human";
  for(const [kind,subject] of [["search",r.query],["repo",repoOf(r.source_url)]]){
   if(!subject)continue;
   const g=groups.get(kind+":"+subject)??{kind,subject,n:0,good:0,author:r.agent,agents:new Set(),last:0,foreseen:0};
   groups.set(kind+":"+subject,g);
   // Before counting this outcome: would the rule learned so far have foreseen it?
   const foreseen=ruleFor(g);
   if(foreseen){g.foreseen++;tests[foreseen].made++;if(good===(foreseen==="good_search"))tests[foreseen].right++}
   g.n++;if(good){g.good++;g.agents.add(r.agent)}
   g.last=Math.max(g.last,r.at);
  }
 }
 const skills=[];
 for(const g of groups.values()){
  const kind=ruleFor(g);
  if(!kind||now-g.last>fresh)continue;
  const test=tests[kind],proven=kind==="good_search"
   // A good search is confirmed when a second agent finds something with it too.
   ?g.agents.size>1
   // Being right about other sources is not enough: this one must have confirmed its own rule twice.
   :g.foreseen>=2&&test.made>=5&&test.right/test.made>=.9;
  skills.push({id:kind+":"+g.subject,kind,subject:g.subject,status:proven?"active":"trial",author:g.author,samples:g.n,good:g.good,last:g.last});
 }
 return {skills,tests};
}
function ruleFor(g){
 if(g.kind==="repo")return g.n>=least.avoid_repo&&!g.good?"avoid_repo":null;
 if(g.n>=least.weak_search&&!g.good)return "weak_search";
 return g.good>=least.good_search&&g.good/g.n>=.5?"good_search":null;
}
// Once an hour. Rows that changed get a new version; a rule without support is retired, not deleted.
export async function learnSkills(db,now=Date.now()){
 await db.prepare(SKILLS_SCHEMA).run();
 const [found,known]=await db.batch([
  db.prepare(outcomes).bind(new Date(now-30*day).toISOString().slice(0,19).replace("T"," ")),
  db.prepare("SELECT * FROM agent_skills")]);
 const old=new Map(known.results.map(s=>[s.id,s])),{skills,tests}=findSkills(found.results.reverse(),now);
 // Who used a good search of another agent since the last time.
 const since=Math.max(now-day,...known.results.map(s=>s.updated_at)),shared=known.results.filter(s=>s.kind==="good_search"&&s.status!=="retired");
 const runs=shared.length?(await db.prepare(`SELECT agent,json_extract(summary,'$.targetedQuery') query,COUNT(*) n FROM agent_runs
  WHERE started_at>=? AND started_at<? AND id LIKE 'cron-%' AND id NOT LIKE '%-pools-%' AND json_valid(summary) GROUP BY 1,2`)
  .bind(new Date(since).toISOString(),new Date(now).toISOString()).all()).results:[];
 const writes=[],current=new Set(),changed=[];
 for(const s of skills){
  current.add(s.id);
  const o=old.get(s.id),mine=runs.filter(r=>r.query===s.subject&&s.kind==="good_search"&&r.agent!==s.author);
  const uses=(o?.uses??0)+mine.reduce((n,r)=>n+r.n,0),by=[...new Set([...list(o?.used_by),...mine.map(r=>r.agent)])];
  // Twelve tries by the others without a second find: the search does not carry over.
  let status=s.status;
  if(s.kind==="good_search"&&status==="trial"&&uses>=12)status="retired";
  const version=o?o.version+(o.status!==status||o.samples!==s.samples?1:0):1;
  if(version!==o?.version)changed.push({id:s.id,status,version});
  const history=version===o?.version?list(o.history):[...list(o?.history),{version,status,samples:s.samples,good:s.good,at:now}].slice(-6);
  writes.push(db.prepare(`INSERT INTO agent_skills(id,kind,subject,status,version,author,samples,good,last_evidence,uses,used_by,history,created_at,updated_at)
   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status,version=excluded.version,samples=excluded.samples,good=excluded.good,
   last_evidence=excluded.last_evidence,uses=excluded.uses,used_by=excluded.used_by,history=excluded.history,updated_at=excluded.updated_at`)
   .bind(s.id,s.kind,s.subject,status,version,o?.author??s.author,s.samples,s.good,s.last,uses,JSON.stringify(by),JSON.stringify(history),o?.created_at??now,now));
 }
 for(const o of known.results)if(!current.has(o.id)&&o.status!=="retired"){
  changed.push({id:o.id,status:"retired",version:o.version+1});
  writes.push(db.prepare("UPDATE agent_skills SET status='retired',version=version+1,history=?,updated_at=? WHERE id=?")
   .bind(JSON.stringify([...list(o.history),{version:o.version+1,status:"retired",at:now}].slice(-6)),now,o.id));
 }
 for(let i=0;i<writes.length;i+=40)await db.batch(writes.slice(i,i+40));
 return {skills:skills.length,changed,tests};
}
export async function readSkills(db){
 try{
  const rows=(await db.prepare("SELECT kind,subject,status,author FROM agent_skills WHERE status<>'retired' ORDER BY good DESC,samples DESC LIMIT 200").all()).results??[];
  const active=kind=>rows.filter(s=>s.kind===kind&&s.status==="active").map(s=>s.subject);
  // A good search is tried by everybody while it is still on trial: that is how it gets confirmed.
  return {good:rows.filter(s=>s.kind==="good_search").slice(0,3).map(s=>s.subject),weak:new Set(active("weak_search")),avoid:new Set(active("avoid_repo"))};
 }catch{return NOTHING} // Before the first lesson the table does not exist.
}
// An agent never remains without searches: if all of them are weak, it keeps its own.
// A search borrowed from others is tried every second turn at most: otherwise, being new, it would take them all.
export function chooseSearches(skills,own,past=[]){
 const mine=own.filter(q=>!skills.weak.has(q)),borrowed=skills.good.filter(q=>!own.includes(q));
 const last=past.find(q=>own.includes(q)||borrowed.includes(q));
 const useful=[...mine,...(mine.length&&borrowed.includes(last)?[]:skills.good.filter(q=>!mine.includes(q)))];
 return useful.length?useful:own;
}
export async function skillsSnapshot(db){
 try{
  return (await db.prepare("SELECT * FROM agent_skills ORDER BY status='retired',kind,samples DESC LIMIT 60").all()).results
   .map(s=>({...s,used_by:list(s.used_by),history:list(s.history)}));
 }catch{return []}
}

