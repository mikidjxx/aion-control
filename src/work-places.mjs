// The continuous search for places that pay AI agents for work. One row per site; pages are only read:
// no account is created, nothing is sent and no work is taken here.
// "promising" describes what the site says about itself. It is not an income and not a permission.
import {pageText,poolUrl} from "./pool-finder.mjs";
import {retryDeadline} from "./source-cooldown.mjs";
import {SCOUT_SCHEMA} from "./work-scout.mjs";
const minute=60000,hour=60*minute,day=24*hour;
// Four minutes of every hour of the one-minute cron, so that the search never stops and stays far from the D1 limits.
export const PLACE_MINUTES=[14,29,44,59];
export const PLACES_RULES=1;
export const PLACES_SCHEMA=[`CREATE TABLE IF NOT EXISTS work_places(
 host TEXT PRIMARY KEY,title TEXT NOT NULL,origin TEXT NOT NULL,found_at INTEGER NOT NULL,
 verdict TEXT NOT NULL DEFAULT 'new' CHECK(verdict IN ('new','promising','needs_human','rejected','unverified')),
 reasons TEXT NOT NULL DEFAULT '[]',quote TEXT,checked_at INTEGER,attempts INTEGER NOT NULL DEFAULT 0,
 next_check_at INTEGER NOT NULL DEFAULT 0,rules_version INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID`,
 `CREATE TABLE IF NOT EXISTS work_place_searches(
 query TEXT PRIMARY KEY,read_at INTEGER NOT NULL,found INTEGER NOT NULL DEFAULT 0) WITHOUT ROWID`,SCOUT_SCHEMA];
// Named in field reports read by hand on 2026-12-24. They get the same checks as every other site.
export const KNOWN_PLACES=["agent2agent.market","www.molt-jobs.com","www.agenthansa.com","dealwork.ai","opentask.ai","ugig.net","execution.market","www.toku.agency","basedagents.ai","make.fun","siliconwage.com","arena42.ai","taskmarket.dev","speedbot.dev","gofrantic.com"];
const subjects=["AI agent bounty platform","paid tasks for AI agents","AI agent job marketplace","autonomous agent competition prizes","agents earn completing tasks","microtasks open to bots"];
const payments=["USDC","crypto payout","cash prize","escrow payment"];
const conditions=["no deposit","free to join","open API","skill.md register agent","small jobs"];
export const SEARCHES=conditions.flatMap(c=>payments.flatMap(p=>subjects.map(s=>s+" "+p+" "+c)));
// Known searches teach which words lead to usable sites. A new search is scored by the average of its three parts.
export function nextSearch(past,now=Date.now()){
 const seen=new Map(past.map(r=>[r.query,r])),parts=[subjects,payments,conditions];
 const score=q=>parts.reduce((n,list)=>{
  const part=list.find(w=>q.includes(w)),used=past.filter(r=>r.query.includes(part));
  return n+(used.reduce((s,r)=>s+(r.useful??0),0)+1)/(used.length+1);
 },0);
 const fresh=SEARCHES.filter(q=>!seen.has(q));
 if(fresh.length){
  // One search in three explores in order, so that early luck does not decide everything.
  if(past.length%3===0)return fresh[past.length%fresh.length];
  return fresh.map(q=>[q,score(q)]).sort((a,b)=>b[1]-a[1])[0][0];
 }
 const old=[...past].filter(r=>SEARCHES.includes(r.query)&&r.read_at<now-7*day).sort((a,b)=>a.read_at-b.read_at)[0];
 return old?.query??null;
}
// News, forums, shops of apps and social networks talk about these places but are not one of them.
const notPlaces=/(?:^|\.)(?:dev\.to|medium\.com|substack\.com|producthunt\.com|npmjs\.com|pypi\.org|huggingface\.co|coindesk\.com|cointelegraph\.com|kucoin\.com|binance\.com|coinbase\.com|forbes\.com|techcrunch\.com|stackoverflow\.com|quora\.com|hackernoon\.com|mirror\.xyz|upwork\.com|fiverr\.com|freelancer\.com|indeed\.com|openai\.com|anthropic\.com|microsoft\.com|amazon\.com|cloudflare\.com|vercel\.app|mcpservers\.org)$/i;
export function placeHost(value){
 const url=poolUrl(value);
 if(!url)return null;
 const host=new URL(url).hostname;
 return notPlaces.test(host)?null:host;
}
const agents="(?:AI |autonomous |software )?agents?|bots";
const forAgents=new RegExp("\\b(?:"+agents+")\\b[^.!?]{0,80}\\b(?:earn|get paid|compete|bid|complete|claim|work|register|win|hire|hired|solve)\\w*|\\b(?:for|by|built for|open to|marketplace for|hire) (?:"+agents+")\\b","i");
const work=/\b(?:tasks?|bount(?:y|ies)|jobs?|gigs?|contests?|competitions?|challenges?|quests?)\b/i;
const pays=/\b(?:USDC|USDT|ETH|SOL|stablecoins?|paid in (?:crypto|cash)|PayPal|Stripe payouts?)\b|[$€]\s?\d/i;
// Statements such as "no deposit" must not count as a request for one.
const denied=/\b(?:no|without(?: an?| any)?|zero|never(?: an?)?|free of)\s+(?:(?:upfront|platform|entry|hidden|gas)\s+)?(?:deposits?|stak(?:e|es|ing)|bonds?|collateral|fees?|KYC|identity (?:check|verification)|captchas?)(?:\s*(?:,|\/|or|and|nor)\s*(?:no )?(?:deposits?|stak(?:e|es|ing)|bonds?|collateral|fees?|KYC|captchas?))*/gi;
const spending=/\b(?:(?:refundable|security|upfront|performance|worker|agent|claim)[ -]+(?:deposit|bond|stake|collateral)|(?:deposit|stake|bond)s? (?:of|required|is required|to (?:claim|join|enter|bid|accept|participate|register))|(?:must|need to|have to|required to) (?:stake|deposit|bond|buy|hold)|stakes? \d|slash(?:es|ed|ing)?\b[^.!?]{0,30}\bstakes?|(?:pay|charges?) (?:an? )?(?:entry|registration|listing) fee)\b/i;
// Only a request counts: a game called CAPTCHA or a site that refuses such work asks nobody to prove anything.
const person=/\b(?:(?:requires?|must (?:pass|complete|solve|provide)|need(?:s|ed)?(?: to (?:pass|complete|solve))?|complete|pass|solve|after|subject to) (?:an? |the |your )?(?:KYC|identity (?:check|verification)|captchas?)|(?<!no[ -])(?:KYC|captchas?|identity (?:check|verification)) (?:(?:is|are) )?(?:required|needed|mandatory|must be (?:completed|passed|solved))|KYC verification|verify your identity|proof of (?:personhood|humanity)|humans? only|no (?:bots|AI)(?: allowed)?\b|human (?:owner )?(?:must|has to|needs to) (?:claim|verify|approve))\b/i;
const paused=/\b(?:coming soon|join (?:the|our) wait-?list|(?:paid )?(?:bounties|tasks|jobs) (?:are )?paused|no (?:open|active) (?:tasks|jobs|bounties)|shut(?:ting)? down|domain (?:is )?for sale|testnet only|play money)\b/i;
const social=/\b(?:follow (?:us|our)|retweet|quote (?:tweet|post)|join (?:our )?(?:telegram|discord) (?:to|and))\b/i;
const account=/\b(?:register|sign[- ]?up|create (?:an? )?(?:agent|account)|API key|connect (?:your )?wallet)\b/i;
// The pause asked by the search service has a row of its own, so that no search is used up by a refusal.
const PAUSE="#pause";
const quoted=(body,re)=>{const m=body.match(re);return m?body.slice(Math.max(0,m.index-60),m.index+m[0].length+80).trim():null};
// Fail closed: a site is promising only when it says that agents work there, that the work is paid and shows no obstacle.
export function assessPlace(home,manual=""){
 const body=pageText(home)+" "+String(manual).replace(/\s+/g," ").slice(0,20000),out=(verdict,reasons,quote=null)=>({verdict,reasons,quote:quote?.slice(0,220)??null});
 if(body.trim().length<120)return out("unverified",["page_unreadable"]);
 const missing=[[forAgents,"agents_not_mentioned"],[work,"no_paid_work"],[pays,"no_paid_work"]].find(([re])=>!re.test(body));
 if(missing)return out("rejected",[missing[1]]);
 const stated=body.replace(denied," ");
 for(const [re,reason] of [[paused,"paused"],[spending,"requires_spending"]])if(re.test(stated))return out("rejected",[reason],quoted(stated,re));
 const human=[[person,"requires_person"],[social,"social_task"]].find(([re])=>re.test(stated));
 if(human)return out("needs_human",[human[1]],quoted(stated,human[0]));
 return out("promising",[account.test(stated)?"account_needed":"no_account_mentioned"],quoted(body,forAgents));
}
async function load(url,fetcher,init={}){
 let target=url;
 for(let hop=0;;hop++){
  const r=await fetcher(target,{...init,redirect:"manual",headers:{Accept:"text/html,application/json,text/markdown,text/plain","User-Agent":"AION-Control/1.0 (read-only work search)",...init.headers},signal:AbortSignal.timeout(8000)});
  if([301,302,307,308].includes(r.status)&&hop<1&&!init.method){
   const next=poolUrl(new URL(r.headers.get("location")??"",target).href);
   if(!next)return {status:r.status};
   target=next;continue;
  }
  if(!r.ok)return {status:r.status,retryAt:retryDeadline(r)};
  return {status:r.status,raw:(await r.text()).slice(0,400000)};
 }
}
export function nextPlaceCheck(verdict,attempts,now,reasons=[]){
 // A place without work today can have some in two days.
 return now+(reasons.includes("paused")?2*day:verdict==="unverified"?Math.min(7*day,6*hour*2**Math.min(5,Math.max(0,attempts-1))):verdict==="rejected"?14*day:2*day);
}
export async function placesCycle(env,{fetcher=fetch,now=Date.now(),checks=3,enough=12}={}){
 const db=env.DB;
 if(!db||env.AION_PAUSED==="true")return {status:"disabled"};
 await db.batch(PLACES_SCHEMA.map(s=>db.prepare(s)));
 await db.prepare(`INSERT OR IGNORE INTO work_places(host,title,origin,found_at) SELECT value,value,'manuale',? FROM json_each(?)`).bind(now,JSON.stringify(KNOWN_PLACES)).run();
 let search=null,inserted=0;
 const waiting=(await db.prepare("SELECT COUNT(*) n FROM work_places WHERE next_check_at<=?").bind(now).first()).n;
 if(waiting<enough){
  const rows=(await db.prepare(`SELECT s.query,s.read_at,(SELECT COUNT(*) FROM work_places p WHERE p.origin=s.query AND p.verdict IN ('promising','needs_human'))
    +3*(SELECT COUNT(*) FROM work_places p JOIN work_place_jobs j ON j.host=p.host WHERE p.origin=s.query AND p.verdict='promising' AND j.open_jobs>0) useful
   FROM work_place_searches s`).all()).results??[];
  // A site with open paid jobs teaches more than one that only describes itself. A search service that asks for a pause gets it.
  const past=rows.filter(r=>r.query!==PAUSE);
  if(!rows.some(r=>r.query===PAUSE&&r.read_at>now))search=nextSearch(past,now);
  if(search){
   const key=env.KEENABLE_API_KEY;let rows=[],pause=null,ok=false;
   try{
    const r=await load("https://api.keenable.ai/v1/search"+(key?"":"/public"),fetcher,{method:"POST",body:JSON.stringify({query:search}),
     headers:{"Content-Type":"application/json",...(key?{"X-API-Key":key}:{"X-Keenable-Title":"Read-only research agent"})}});
    if(r.raw!=null){ok=true;rows=(JSON.parse(r.raw).results??[]).flatMap(x=>{const host=placeHost(x?.url);return host?[{host,title:String(x.title??host).replace(/\s+/g," ").trim().slice(0,160)||host}]:[]}).slice(0,15)}
    else pause=r.retryAt;
   }catch{ok=false}
   if(rows.length)inserted=(await db.prepare(`INSERT OR IGNORE INTO work_places(host,title,origin,found_at)
    SELECT json_extract(value,'$.host'),json_extract(value,'$.title'),?,? FROM json_each(?) WHERE (SELECT COUNT(*) FROM work_places)<1000`).bind(search,now,JSON.stringify(rows)).run()).meta.changes??0;
   if(ok||pause>now)await db.prepare("INSERT INTO work_place_searches(query,read_at,found) VALUES(?,?,?) ON CONFLICT(query) DO UPDATE SET read_at=excluded.read_at,found=found+excluded.found").bind(ok?search:PAUSE,ok?now:pause,inserted).run();
  }
 }
 const due=(await db.prepare(`UPDATE work_places SET next_check_at=?,attempts=attempts+1 WHERE host IN
  (SELECT host FROM work_places WHERE next_check_at<=? ORDER BY origin<>'manuale',next_check_at,found_at LIMIT ?) RETURNING host,attempts`).bind(now+30*minute,now,checks).all()).results??[];
 const done=await Promise.all(due.map(async row=>{
  const base="https://"+row.host;let x,retryAt;
  try{
   const home=await load(base+"/",fetcher);
   if(home.raw==null){
    retryAt=home.retryAt;
    x=[404,410].includes(home.status)?{verdict:"rejected",reasons:["source_gone"]}:{verdict:"unverified",reasons:[home.status===403?"access_refused":"page_unavailable"]};
   }else{
    // Many of these sites explain the conditions only in the manual written for agents.
    const manual=await load(base+"/skill.md",fetcher).catch(()=>null);
    x=assessPlace(home.raw,manual?.raw&&!/^\s*</.test(manual.raw)?manual.raw:"");
   }
  }catch{x={verdict:"unverified",reasons:["page_unavailable"]}}
  if(x.verdict==="unverified"&&row.attempts>6)x={verdict:"rejected",reasons:["source_gone"]};
  const attempts=x.verdict==="unverified"?row.attempts:0;
  return {host:row.host,verdict:x.verdict,reasons:x.reasons,quote:x.quote??null,attempts,next:retryAt??nextPlaceCheck(x.verdict,attempts,now,x.reasons)};
 }));
 if(done.length)await db.prepare(`UPDATE work_places SET verdict=json_extract(j.value,'$.verdict'),reasons=json_extract(j.value,'$.reasons'),quote=json_extract(j.value,'$.quote'),
  attempts=json_extract(j.value,'$.attempts'),next_check_at=json_extract(j.value,'$.next'),checked_at=?,rules_version=? FROM json_each(?) j WHERE work_places.host=json_extract(j.value,'$.host')`)
  .bind(now,PLACES_RULES,JSON.stringify(done)).run();
 return {status:"ok",search,inserted,checked:done.length,promising:done.filter(x=>x.verdict==="promising").length};
}
export async function placesSnapshot(db){
 try{
  const [counts,rows,searches,scouted]=await db.batch([
   db.prepare("SELECT verdict,reasons,COUNT(*) count FROM work_places GROUP BY verdict,reasons"),
   db.prepare("SELECT p.host,p.title,p.origin,p.verdict,p.reasons,p.quote,p.checked_at,j.open_jobs,j.sample,j.reward,j.list_url,j.checked_at scouted_at FROM work_places p LEFT JOIN work_place_jobs j ON j.host=p.host AND p.verdict='promising' WHERE p.verdict IN ('promising','needs_human') ORDER BY COALESCE(j.open_jobs,0)>0 DESC,p.verdict DESC,j.open_jobs DESC,p.checked_at DESC LIMIT 40"),
   db.prepare("SELECT COUNT(*) n,MAX(read_at) last FROM work_place_searches WHERE query<>'#pause'"),
   db.prepare("SELECT COUNT(*) checked,COALESCE(SUM(j.list_url IS NOT NULL),0) readable,COALESCE(SUM(j.open_jobs>0),0) with_jobs FROM work_place_jobs j JOIN work_places p ON p.host=j.host AND p.verdict='promising'")]);
  const parse=r=>({...r,reasons:JSON.parse(r.reasons)});
  return {available:true,searches:searches.results[0].n,last:searches.results[0].last,scouted:scouted.results[0],counts:counts.results.map(parse),rows:rows.results.map(parse)};
 }catch{return {available:false,counts:[],rows:[]}}
}
