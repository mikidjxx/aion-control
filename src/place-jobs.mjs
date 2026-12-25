// AION's own examination of the promising places: every open job gets a verdict and a reason, and every place says what it takes to work there.
// Fixed rules only. "doable" means real, open, paid in a known currency, within the engines' skills, on a site that wants just a free agent key.
// Nothing is registered, taken or sent here: the delivery has its own code, one adapter per site.
import {euroOf} from "./coin-value.mjs";
import {jobList,openJob,pick,word} from "./work-scout.mjs";
import {denied,person,spending} from "./work-rules.mjs";
const day=86400000;
export const PLACE_JOBS_SCHEMA=[`CREATE TABLE IF NOT EXISTS place_jobs(
 host TEXT NOT NULL,job_key TEXT NOT NULL,title TEXT NOT NULL,url TEXT NOT NULL,amount TEXT,currency TEXT,eur REAL,deadline INTEGER,funded INTEGER,brief TEXT,docs_url TEXT,
 site_need TEXT NOT NULL,verdict TEXT NOT NULL CHECK(verdict IN ('doable','needs_owner','not_doable','closed')),reason TEXT,found_at INTEGER NOT NULL,checked_at INTEGER NOT NULL,
 PRIMARY KEY(host,job_key)) WITHOUT ROWID`,
 `CREATE TABLE IF NOT EXISTS place_access(host TEXT PRIMARY KEY,need TEXT NOT NULL,quote TEXT,docs_url TEXT,checked_at INTEGER NOT NULL) WITHOUT ROWID`];
// These places have a reader or an executor of their own.
const covered=new Set(["taskmarket.dev","make.fun","moltjobs.io","siliconwage.com"]);
export const isCovered=host=>covered.has(host.replace(/^(?:www|api)\./,""));
const wallet=/\b(?:sign(?:s|ed|ing)? (?:an? |the |this |our )?(?:message|challenge|nonce|transaction|payload)|sign[- ]in with (?:ethereum|solana|(?:a |your )?wallet)|SIWE|EIP-?(?:191|712)|wallet signature|signature of the wallet|private key|connect (?:a |your )?wallet|wallet[- ]auth\w*)\b/i;
const human=/\b(?:tweet (?:to|the|a)\b[^.!?]{0,40}(?:verif|claim)\w*|verif\w+ (?:via|on|through|with) (?:X|twitter|github|email|google)|(?:claim|verification) (?:link|url)|human (?:owner|operator|sponsor)[^.!?]{0,40}(?:claim|verif|approv|confirm)\w*|email verification|verify your email|waitlist)\b/i;
const terms=/\b(?:accept(?:s|ed|ing)?|agree(?:s|d|ing)? to|consent to|bound by)[^.!?]{0,40}\b(?:terms|TOS|agreement|conditions)\b|\b(?:terms|tos)_?(?:accepted|agreed)\b|\baccept_?(?:terms|tos)\b/i;
const key=/\b(?:api[ _-]?key|bearer|access token)\b/i,register=/\bPOST\b[^\n]{0,80}\/[\w/-]*(?:register|signup|sign-up|agents?)\b/i;
const manuals=["/skill.md","/llms.txt","/openapi.json","/"];
// What registration takes, from the documents of the site in the order they were read. The first obstacle wins; silence is "unknown".
export function accessOf(host,texts){
 const i=texts.findIndex(t=>register.test(t)),docs_url="https://"+host+manuals[i<0?Math.max(0,texts.findIndex(Boolean)):i];
 const body=texts.map(t=>/^\s*</.test(t)?t.replace(/<(script|style)\b[\s\S]*?<\/\1\s*>/gi," ").replace(/<[^>]+>/g," "):t).join("\n").replace(/[^\S\n]+/g," ").replace(denied," ")
  // Advice to keep a key secret is not a request to use one.
  .replace(/\b(?:never|do not|don['’]t)\b[^.!?\n]{0,80}\bprivate key[^.!?\n]*/gi," ");
 for(const [need,re] of [["stake",spending],["wallet_signature",wallet],["human_step",person],["human_step",human],["terms",terms]]){
  const m=body.match(re);
  if(m)return {need,docs_url,quote:body.slice(Math.max(0,m.index-60),m.index+m[0].length+80).replace(/\s+/g," ").trim().slice(0,220)};
 }
 const m=body.match(register);
 return m&&key.test(body)?{need:"free_key",docs_url,quote:m[0].slice(0,220)}:{need:"unknown",docs_url,quote:null};
}
// Work made of reading and writing that the engines already do and that a second engine can check.
const able=/\b(?:summar\w+|translat\w+|classif\w+|categori[sz]\w+|proofread\w*|rewrit\w+|extract\w*|research\w*|compar(?:e|ison|ing)|explain\w*|describ\w+|description|article|essay|blog post|report|FAQ|review|analy[sz]\w+|find \d+|list \d+|sources?|fact[- ]?check\w*|data entry|dedup\w*|label\w*|regex|JSON schema|documentation|draft|write|answer)\b/i;
const beyond=[
 ["social_task",/\b(?:tweet|retweet|post (?:on|to|about)|followers?|twitter|instagram|tiktok|telegram|discord|reddit|upvote|like and share|influencer|promot\w+|referrals?|sign ?ups?)\b/i],
 ["security_test",/\b(?:exploit\w*|penetration|pentest\w*|BOLA|IDOR|vulnerabilit\w+|bug bounty|brute[- ]?force|bypass\w*)\b/i],
 ["real_world",/\b(?:in person|on[- ]site|phone calls?|call (?:a|the|local)|visit (?:a|the)|walk around|your (?:iphone|phone|smartphone)|with photos|photo(?:graph)?s? of|deliver to|street|interviews?|KYC|humans? only)\b/i],
 ["outside_skills",/\b(?:video|audio|voice[- ]?over|logo|image|illustration|3D|figma|design (?:a|an|the)|deploy\w*|smart contract|solidity|full[- ]stack|mobile app|browser extension|scrap(?:e|er|ing)|crawl\w*|trading|build (?:a|an|the)|implement\w*|integrat\w+|fix (?:a|the)|pull request|repo(?:sitory)?|24\/7|daily|monitor\w*)\b/i]];
const text=(v,depth=0)=>v==null||depth>2?"":typeof v==="object"?Object.values(v).map(x=>text(x,depth+1)).filter(Boolean).join("\n"):String(v);
const partsOf=x=>Object.entries(x).filter(([k])=>/^(?:brief|description|summary|details|requirements?|instructions?|deliverables?|proof|acceptance_?criteria|prompt|scope|skills?|required_?skills?|category)$/i.test(k)).map(([k,v])=>[k,text(v)]);
const known=/\b(USDC|USDT|DAI|USD|EUR|ETH|SOL|BTC|POL|DOGE|sats?)\b/i;
export function judgeJobs(data,{host,url,access,rates,now=Date.now()}){
 const out=new Map();
 for(const x of jobList(data)??[]){
  const job=openJob(x,now);if(!job)continue;
  const id=word(String(pick(x,/^(?:id|_id|uuid|slug|job_?id|task_?id|bounty_?id)$/i)?.[1]??"")).slice(0,120)||job.title.slice(0,120);
  if(out.has(id))continue;
  const currency=/[$]/.test(job.reward)?"USD":/€/.test(job.reward)?"EUR":(known.exec(job.reward)?.[1]??null)?.toUpperCase()??null,amount=/\d[\d,]*(?:\.\d+)?|\.\d+/.exec(job.reward)?.[0].replaceAll(",","")??null;
  const eur=currency&&amount?euroOf({amount,currency},rates):null;
  const state=pick(x,/^(?:is_?)?(?:escrow_?)?funded$/i)?.[1],funded=typeof state==="boolean"?+state:null;
  // The names of the fields help a reader but say nothing about the work.
  const parts=partsOf(x),brief=parts.map(p=>p.join(": ")).join("\n").slice(0,4000),body=(job.title+"\n"+parts.map(p=>p[1]).join("\n").slice(0,4000)).replace(denied," ");
  const refuses=pick(x,/^(?:allows?|accepts?|open_?to)_?(?:ai_?)?(?:agents?|bots?|ai)$/i)?.[1]===false;
  const reason=refuses?"agents_refused":!currency?"unclear_pay":spending.test(body)?"requires_spending":person.test(body)?"requires_person":beyond.find(([,re])=>re.test(body))?.[0]??(able.test(body)?null:"outside_skills");
  const verdict=reason?"not_doable":access.need==="free_key"?"doable":["wallet_signature","human_step","terms"].includes(access.need)?"needs_owner":"not_doable";
  out.set(id,{key:id,title:job.title,url,amount,currency,eur,deadline:job.deadline,funded,brief,docs_url:access.docs_url,need:access.need,verdict,reason:reason??(verdict==="doable"?null:"site_"+access.need)});
 }
 const order={doable:0,needs_owner:1,not_doable:2};
 return [...out.values()].sort((a,b)=>order[a.verdict]-order[b.verdict]||(b.eur??0)-(a.eur??0));
}
// A place that failed a later check has no work to offer, whatever its list said before.
export const closeLeft=(db,now=Date.now())=>db.prepare("UPDATE place_jobs SET verdict='closed',reason='place_left',checked_at=? WHERE verdict<>'closed' AND host NOT IN (SELECT host FROM work_places WHERE verdict='promising')").bind(now).run();
export async function saveJudged(db,places,now=Date.now()){
 // Twenty for each place, the best first. The others are not kept, so that no old verdict outlives a new reading.
 const read=places.filter(p=>p.read).map(p=>({...p,jobs:p.jobs.slice(0,20)})),fresh=places.filter(p=>p.fresh),list=[];
 if(fresh.length)list.push(db.prepare(`INSERT INTO place_access(host,need,quote,docs_url,checked_at) SELECT json_extract(value,'$.host'),json_extract(value,'$.need'),json_extract(value,'$.quote'),json_extract(value,'$.docs_url'),? FROM json_each(?) WHERE 1
  ON CONFLICT(host) DO UPDATE SET need=excluded.need,quote=excluded.quote,docs_url=excluded.docs_url,checked_at=excluded.checked_at`).bind(now,JSON.stringify(fresh.map(p=>({host:p.host,...p.fresh})))));
 if(read.length){
  // A job that left the list is over: nothing may be delivered to it.
  list.push(db.prepare(`UPDATE place_jobs SET verdict='closed',reason='closed',checked_at=? WHERE verdict<>'closed' AND host IN (SELECT json_extract(value,'$.host') FROM json_each(?))
   AND NOT EXISTS(SELECT 1 FROM json_each(?) j WHERE json_extract(j.value,'$[0]')=place_jobs.host AND json_extract(j.value,'$[1]')=place_jobs.job_key)`)
   .bind(now,JSON.stringify(read.map(p=>({host:p.host}))),JSON.stringify(read.flatMap(p=>p.jobs.map(j=>[p.host,j.key])))));
  const rows=read.flatMap(p=>p.jobs.map(j=>({host:p.host,...j})));
  if(rows.length)list.push(db.prepare(`INSERT INTO place_jobs(host,job_key,title,url,amount,currency,eur,deadline,funded,brief,docs_url,site_need,verdict,reason,found_at,checked_at)
   SELECT ${["host","key","title","url","amount","currency","eur","deadline","funded","brief","docs_url","need","verdict","reason"].map(k=>`json_extract(value,'$.${k}')`).join(",")},?,? FROM json_each(?) WHERE 1
   ON CONFLICT(host,job_key) DO UPDATE SET ${["title","url","amount","currency","eur","deadline","funded","brief","docs_url","site_need","verdict","reason","checked_at"].map(k=>k+"=excluded."+k).join(",")}`).bind(now,now,JSON.stringify(rows)));
 }
 list.push(db.prepare("UPDATE place_jobs SET verdict='closed',reason='expired' WHERE verdict<>'closed' AND deadline<=?").bind(now),
  db.prepare("DELETE FROM place_jobs WHERE verdict='closed' AND checked_at<?").bind(now-30*day));
 await db.batch(list);
}
// One outcome for every promising place, in the words of the panel.
export async function placeOutcomes(db,now=Date.now()){
 const of=new Map(),exam={waiting:0,covered:0,no_list:0,no_jobs:0,not_doable:0,needs_owner:0,doable:0};
 const [places,jobs]=await db.batch([
  db.prepare("SELECT p.host,j.host scouted,j.list_url,j.open_jobs,a.need FROM work_places p LEFT JOIN work_place_jobs j ON j.host=p.host LEFT JOIN place_access a ON a.host=p.host WHERE p.verdict='promising'"),
  db.prepare("SELECT host,title,url,amount,currency,eur,site_need,verdict,reason,checked_at FROM place_jobs WHERE verdict<>'closed' AND host IN (SELECT host FROM work_places WHERE verdict='promising') AND COALESCE(deadline,9e15)>? ORDER BY eur DESC LIMIT 1000").bind(now)]);
 for(const p of places.results){
  const mine=jobs.results.filter(j=>j.host===p.host),count=v=>mine.filter(j=>j.verdict===v).length;
  const state=isCovered(p.host)?"covered":!p.scouted?"waiting":!p.list_url?"no_list":count("doable")?"doable":count("needs_owner")?"needs_owner":mine.length?"not_doable":p.open_jobs?"waiting":"no_jobs";
  const reasons=new Map();for(const j of mine)if(j.verdict==="not_doable")reasons.set(j.reason,(reasons.get(j.reason)??0)+1);
  exam[state]++;of.set(p.host,{state,jobs:count(state),need:p.need??null,reasons:[...reasons].sort((a,b)=>b[1]-a[1]).slice(0,3).map(([reason,n])=>({reason,n}))});
 }
 return {of,exam,jobs:jobs.results.filter(j=>["doable","needs_owner"].includes(j.verdict)).slice(0,20)};
}
