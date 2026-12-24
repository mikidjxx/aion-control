// Which of the promising places really have paid work open now? Each site's own public documents say where its list of jobs is.
// The list is only read: no account, no key, nothing is sent and no job is taken here. What a site writes stays a claim of
// that site: an open job is not an income, and its amount is shown as written.
import {poolUrl} from "./pool-finder.mjs";
import {retryDeadline} from "./source-cooldown.mjs";
const hour=3600000,day=24*hour;
// Its own minutes of the one-minute cron, taken from different agents: with the search for places a run would make too many requests.
export const SCOUT_MINUTES=[10,21,37,53];
export const SCOUT_SCHEMA=`CREATE TABLE IF NOT EXISTS work_place_jobs(
 host TEXT PRIMARY KEY,list_url TEXT,open_jobs INTEGER,sample TEXT,reward TEXT,misses INTEGER NOT NULL DEFAULT 0,
 checked_at INTEGER NOT NULL,next_check_at INTEGER NOT NULL) WITHOUT ROWID`;
const documents=["/skill.md","/llms.txt","/openapi.json","/"];
const guesses=["/api/tasks","/api/v1/tasks","/api/jobs","/api/v1/jobs","/api/bounties","/api/competitions"];
const listed=/\/(?:tasks|jobs|bounties|gigs|quests|challenges|competitions|contests|listings)(?:\/(?:open|available|public))?\/?$/i;
// The site itself, or another name of the same owner such as api.example.com. Shared hosting has many owners.
const shared=/(?:^|\.)(?:workers\.dev|pages\.dev|onrender\.com|vercel\.app|netlify\.app|github\.io|fly\.dev|railway\.app|herokuapp\.com|replit\.app|web\.app)$/i;
const plain=host=>host.replace(/^(?:www|api|app|docs)\./,"");
const sameOwner=(a,b)=>a===b||!shared.test(a)&&!shared.test(b)&&plain(a)===plain(b);
// Addresses of job lists written in the documents of a site, the most explicit first, then a few usual ones.
export function listUrls(host,texts){
 const body=texts.join("\n").slice(0,500000),bases=new Set(["https://"+host]),out=new Map();
 const add=(value,score)=>{
  const url=poolUrl(value);
  if(!url||/[{}<>:]|%7B/i.test(url.slice(8))||!listed.test(new URL(url).pathname)||!sameOwner(new URL(url).hostname,host))return;
  out.set(url.replace(/\/$/,""),Math.max(out.get(url.replace(/\/$/,""))??0,score));
 };
 // Documents repeat the same addresses many times: each one is examined once.
 for(const found of new Set(body.match(/https:\/\/[a-z0-9.-]+(?:\/[^\s"'`<>()\[\]|\\]*)?/gi))){
  const clean=found.replace(/[.,;]+$/,"").split(/[?#]/)[0];let u;try{u=new URL(clean)}catch{continue}
  if(!sameOwner(u.hostname,host))continue;
  const api=u.pathname.match(/^((?:\/[\w-]+)*?\/(?:api(?:\/v\d+)?|v\d+))(?:\/|$)/);
  if(api)bases.add(u.origin+api[1]);
  if(u.hostname.startsWith("api."))bases.add(u.origin);
  add(clean,/\/api\b|\/\/api\./.test(clean)?4:2);
 }
 for(const m of new Map(Array.from(body.matchAll(/(GET\s+|["'`\s(])(\/[\w./-]*(?:tasks|jobs|bounties|gigs|quests|challenges|competitions|contests|listings)(?:\/(?:open|available|public))?)(?=[\s"'`)?,|]|$)/gi),m=>[m[0],m])).values())
  for(const base of [...bases].slice(0,6)){
   const own=new URL(base),path=own.pathname!=="/"&&!m[2].startsWith(own.pathname)?own.pathname+m[2]:m[2];
   add(own.origin+path,(m[1].startsWith("GET")?5:1)+(/\/api\b|^\/v\d/.test(path)||own.hostname.startsWith("api.")?1:0));
  }
 for(const path of guesses)add("https://"+host+path,0);
 return [...out].sort((a,b)=>b[1]-a[1]).map(x=>x[0]);
}
const word=v=>typeof v==="string"?v.replace(/\s+/g," ").trim():"";
const pick=(x,names)=>{for(const [k,v] of Object.entries(x))if(names.test(k)&&v!=null&&v!=="")return [k,v];return null};
// A state that is not known to mean "open" does not count.
const openState=/^(?:open|opened|active|available|published|live|new|posted|listed|funded|biddable|accepting|(?:open|accepting)[ _-](?:for[ _-])?(?:bids?|bidding|applications?|submissions?|entries|claims?))$/i;
const notMoney=/credit|point|karma|\bxp\b|testnet|sepolia|devnet|reputation/i;
const amounts=/^(?:net_?|total_?|max_?)?(?:reward|bounty|price|budget|payout|prize|payment|pay|amount|compensation)(?:_?(?:amount|usdc?|usdt|sol|sats?|eur|max|pool|total|value|cents|minor))*$/i;
// The amount as the site writes it, or null when nothing says that the job pays money.
export function rewardOf(job){
 for(const [k,v] of Object.entries(job)){
  if(!amounts.test(k)||v==null)continue;
  const inner=typeof v==="object"?pick(v,/^(?:amount|value|usdc?|max|total)$/i)?.[1]:v,n=Number(String(inner??"").replace(/[^0-9.]/g,""));
  if(!(n>0))continue;
  const currency=word(pick(typeof v==="object"?v:{},/^(?:currency|token|symbol|unit|asset)$/i)?.[1])||word(pick(job,/^(?:reward_?|payment_?|price_?)?(?:currency|token|symbol|asset)$/i)?.[1]);
  if(notMoney.test(currency+" "+k+" "+word(String(inner))))return null;
  const written=word(String(inner)).slice(0,30);
  return written+(/[a-z$€]/i.test(written)?"":" "+(currency.slice(0,12)||/usdc|usdt|usd|sol|sats|eur/i.exec(k)?.[0].toUpperCase()||"(valuta non indicata)"));
 }
 return null;
}
export function openJobs(data,now=Date.now()){
 const lists=[],visit=(x,depth)=>{if(Array.isArray(x))lists.push(x);else if(x&&typeof x==="object"&&depth<3)Object.values(x).forEach(v=>visit(v,depth+1))};
 visit(data,0);
 // A list of something else, such as endpoints or categories, has no titles with a state or an amount.
 const jobs=lists.map(l=>l.filter(x=>x&&typeof x==="object"&&word(pick(x,/^(?:title|name|description|summary|prompt)$/i)?.[1])&&(pick(x,/^(?:status|state)$/i)||Object.keys(x).some(k=>amounts.test(k))))).sort((a,b)=>b.length-a.length)[0];
 if(!jobs?.length)return lists.some(l=>!l.length)?{open:0,sample:null,reward:null}:null;
 const titles=new Map();
 for(const x of jobs.slice(0,200)){
  const title=word(pick(x,/^title$/i)?.[1]??pick(x,/^(?:name|summary|description|prompt)$/i)?.[1]).slice(0,160),end=pick(x,/^(?:deadline|expir\w*|due\w*|(?:deadline|ends?|closes?|valid|submission|bidding)_?(?:at|date|time|until|deadline|ends?(?:_?at)?))$/i)?.[1];
  const time=typeof end==="number"?(end<1e11?end*1000:end):Date.parse(end??""),state=pick(x,/^(?:status|state)$/i)?.[1]??"open";
  if(!openState.test(word(state))||time<=now||pick(x,/^(?:is_?)?(?:escrow_?)?funded$/i)?.[1]===false||pick(x,/^(?:is_?)?(?:demo|test|testnet|sandbox)$/i)?.[1]===true||notMoney.test(word(pick(x,/^(?:network|chain)$/i)?.[1])))continue;
  if(/^\W*(?:test|demo|example|sample)[\W\d]*$|\b(?:test|demo|example|sample|dummy) (?:listing|job|task|gig|post|bounty)\b/i.test(title))continue;
  const reward=rewardOf(x);
  // Copies of one job count once.
  if(title&&reward&&!titles.has(title))titles.set(title,reward);
 }
 const first=[...titles][0];
 // With no open job, the title of an excluded one tells an empty list from one whose jobs were all left out.
 return {open:titles.size,sample:first?.[0]??(word(pick(jobs[0],/^(?:title|name|description)$/i)?.[1]).slice(0,160)||null),reward:first?.[1]??null};
}
async function get(url,fetcher){
 const r=await fetcher(url,{redirect:"manual",headers:{Accept:"application/json,text/markdown,text/plain,text/html","User-Agent":"AION-Control/1.0 (read-only work search)"},signal:AbortSignal.timeout(6000)});
 return r.ok?{raw:(await r.text()).slice(0,800000)}:{status:r.status,retryAt:retryDeadline(r)};
}
async function readList(url,fetcher,now){
 try{const r=await get(url,fetcher);return r.raw==null?r:{jobs:openJobs(JSON.parse(r.raw),now)}}catch{return {}}
}
async function scoutPlace(row,fetcher,now,tries){
 const done=(url,jobs)=>({host:row.host,url,open:jobs.open,sample:jobs.sample,reward:jobs.reward,misses:0,next:now+(jobs.open?6*hour:day)});
 // The list found last time is enough while it answers.
 if(row.list_url){
  const r=await readList(row.list_url,fetcher,now);
  if(r.jobs)return done(row.list_url,r.jobs);
  if(r.retryAt>now)return {host:row.host,url:row.list_url,open:null,sample:null,reward:null,misses:row.misses,next:r.retryAt};
 }
 const texts=(await Promise.all(documents.map(p=>get("https://"+row.host+p,fetcher).catch(()=>null)))).map(r=>(r?.raw??"").slice(0,120000));
 let empty=null;
 for(const url of listUrls(row.host,texts).slice(0,tries)){
  const r=await readList(url,fetcher,now);
  if(r.jobs?.open)return done(url,r.jobs);
  if(r.jobs)empty??=[url,r.jobs];
  if(r.retryAt>now)break;
 }
 if(empty)return done(...empty);
 const misses=(row.misses??0)+1;
 return {host:row.host,url:null,open:null,sample:null,reward:null,misses,next:now+Math.min(30,3*2**Math.min(4,misses-1))*day};
}
export async function scoutJobs(db,{fetcher=fetch,now=Date.now(),places=2,tries=5}={}){
 await db.prepare(SCOUT_SCHEMA).run();
 const due=(await db.prepare(`SELECT p.host,j.list_url,COALESCE(j.misses,0) misses FROM work_places p LEFT JOIN work_place_jobs j ON j.host=p.host
  WHERE p.verdict='promising' AND COALESCE(j.next_check_at,0)<=? ORDER BY j.host IS NOT NULL,j.next_check_at,p.found_at LIMIT ?`).bind(now,places).all()).results??[];
 if(!due.length)return {read:0,withJobs:0};
 const seen=await Promise.all(due.map(row=>scoutPlace(row,fetcher,now,tries)));
 await db.prepare(`INSERT INTO work_place_jobs(host,list_url,open_jobs,sample,reward,misses,checked_at,next_check_at)
  SELECT json_extract(value,'$.host'),json_extract(value,'$.url'),json_extract(value,'$.open'),json_extract(value,'$.sample'),json_extract(value,'$.reward'),json_extract(value,'$.misses'),?,json_extract(value,'$.next') FROM json_each(?) WHERE 1
  ON CONFLICT(host) DO UPDATE SET list_url=excluded.list_url,open_jobs=excluded.open_jobs,sample=excluded.sample,reward=excluded.reward,misses=excluded.misses,checked_at=excluded.checked_at,next_check_at=excluded.next_check_at`)
  .bind(now,JSON.stringify(seen)).run();
 return {read:seen.length,withJobs:seen.filter(x=>x.open).length};
}
