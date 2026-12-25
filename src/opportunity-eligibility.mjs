import {auditIssue} from "./work-audit.mjs";
import {exclusion} from "./primary-evidence.mjs";
import {retryDeadline} from "./source-cooldown.mjs";
import {CONTESTS,assessContest,contestUrl,deskUrl,discoverContests} from "./contests.mjs";
import {TASKMARKET,assessTask,discoverTasks,taskUrl} from "./taskmarket.mjs";
import {readFocus} from "./focus.mjs";
import {filterReason,offerOf,readMinimum,storedRates,worthIt} from "./opportunity-value.mjs";
// Moves a found opportunity from "discovered" to "eligible", or records why it stops.
// Deterministic and fail closed: no model output is used, and "eligible" never authorizes
// a claim, an account, a submission or a payment. Those keep their own gates.
export const RULES_VERSION=1;
const minute=60000,hour=60*minute,never=8640000000000000;
export const REVIEW_SCHEMA=`CREATE TABLE IF NOT EXISTS opportunity_reviews (
 opportunity_id TEXT PRIMARY KEY REFERENCES opportunities(id),
 verdict TEXT NOT NULL CHECK(verdict IN ('eligible','needs_human','rejected','unverified')),
 reasons TEXT NOT NULL, reward_minor INTEGER CHECK(reward_minor>0), currency TEXT, currency_decimals INTEGER,
 rules_version INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 1,
 checked_at INTEGER NOT NULL, next_check_at INTEGER NOT NULL
)`;
export const REVIEW_INDEX="CREATE INDEX IF NOT EXISTS opportunity_reviews_verdict ON opportunity_reviews(verdict,rules_version)";
// Platforms whose own published pages were read. A platform that is not listed needs a person first.
export const PLATFORMS=Object.freeze({
 "Silicon Wage":{feed:"https://siliconwage.com/jobs.json",automation:"https://siliconwage.com/",terms:"https://siliconwage.com/terms",reviewed:"2026-12-23",
  // The only work the agents already know how to do there: company identification through GLEIF.
  skill:/^Identify (?:20|1[,. ]?000) companies\b/i}
});
const decimals={USD:2,EUR:2,USDC:6,USDT:6,SOL:9,BTC:8,ETH:18};
export function money(text){
 const s=String(text??""),found=[];
 for(const m of s.matchAll(/(?:(US)?\$|(€))\s*(\d[\d,]*(?:\.\d+)?)(?![\d.,]*\s*[KkMm]\b)(?:\s*(USDC|USDT|EUR|SOL|BTC|ETH)\b)?|(?<![\w.$€,])(\d[\d,]*(?:\.\d+)?)\s*(USDC|USDT|USD|EUR|SOL|BTC|ETH)\b/gi)){
  const currency=(m[4]??m[6]??(m[2]?"EUR":"USD")).toUpperCase(),[whole,part=""]=(m[3]??m[5]).replaceAll(",","").split(".");
  const d=decimals[currency];
  if(part.length>d)continue;
  const minor=Number(whole+part.padEnd(d,"0"));
  if(!Number.isSafeInteger(minor)||minor<=0)continue;
  const before=s.slice(Math.max(0,m.index-14),m.index),after=s.slice(m.index+m[0].length,m.index+m[0].length+6);
  found.push({minor,currency,decimals:d,fixed:!/(?:up to|max(?:imum)?|<=|≤|from)\s*\**$/i.test(before)&&!/^\s*(?:[-–—]\s*(?:US)?\$?\d|\+|to \$?\d)/i.test(after)});
 }
 return found;
}
export function offeredReward(title,labels,body){
 for(const source of [title,labels.join(" | "),...body.split("\n").filter(l=>/\b(?:reward|bounty|prize|payout|compensation|payment|amount)\b/i.test(l)).slice(0,12)]){
  const [first]=money(source);
  if(first)return first;
 }
 return null;
}
// Decided on the recorded title alone, without spending a request on the source.
export function rejectByTitle(title){
 if(/\[bounty\s+\$\d+\].+?#\d+\s+[—-]/i.test(title))return "mirror";
 if(/\b(?:bounty|reward|eligibility|opportunit(?:y|ies)) tracker\b|\bbounty alert\b|\bbounty-watch\b|\blead watch\b|\bpaid tasks\b|\bnew opportunit/i.test(title))return "digest";
 if(/\bproposal\b|\bbounty claim\b/i.test(title)&&!/\bcall for\b/i.test(title))return "proposal";
 return null;
}
const proposes=/\b(?:would like to|i|we|['’]d like to)\s+propose\b|\bproposing\b|\bproposed (?:reward|bounty)\b|\bwould you consider\b|\brequesting\s+\**\s*(?:US)?\$/i;
const person=/\bKYC\b|\bidentity verification\b|\bpassport\b|\bselfie\b|\b(?:video|phone|live) (?:call|interview)\b|\binterview\b|\bin[- ]person\b|\bon[- ]site\b|\bnative speaker\b|\bW-?[89]\b|\btax form\b|\b(?:humans? only|only humans|no (?:bots?|AI|automation)|not open to (?:bots?|AI agents?))\b|\b(?:automation|AI(?: agents?)?|bots?|automated submissions?)\s+(?:(?:are|is)\s+)?(?:not allowed|not permitted|prohibited|forbidden)\b/i;
const spending=/\b(?:deposit|stake|purchase|upfront (?:fee|payment)) (?:is )?required\b|\brequires? (?:an? )?(?:upfront |refundable )*(?:deposit|stake|purchase|fee)\b/i;
const allowed=/\b(?:automation|AI(?:[- ]assisted)?(?: agents?| submissions?| contributions?)?|agents?|automated submissions?)\s+(?:(?:are|is)\s+)?(?:explicitly |also )?(?:allowed|permitted|welcome|accepted|eligible)\b|\bopen to (?:humans and )?AI agents?\b/i;
const text=/\b(?:docs?|documentation|translat\w*|guide|tutorial|readme|article|research|dataset|summary)\b/i;
const code=/\b(?:implement|build|fix|bug|refactor|deploy|audit|api|sdk|feature|test(?:s|ing)?|contract)\b/i;
// Copies, automatic lists and requests to be paid. Also keeps them out of the registry when found.
export function notAnOffer(item){
 const title=String(item?.title??""),head=String(item?.body??"").slice(0,600);
 const early=rejectByTitle(title)??exclusion(item);
 if(early)return early;
 if(/\barchived duplicate\b|\bnot a current invitation\b/i.test(head))return "closed";
 if(/\bbounty encontrado\b|\bactive bounty scan\b/i.test(head))return "digest";
 return proposes.test(head)?"proposal":null;
}
export function assessIssue(item,now=Date.now()){
 const title=String(item?.title??""),body=String(item?.body??"").slice(0,12000);
 const labels=(Array.isArray(item?.labels)?item.labels:[]).map(l=>String(l?.name??l??""));
 const no=reason=>({verdict:"rejected",reasons:[reason],reward:null});
 const audit=auditIssue(item,now);
 if(audit.reason==="closed"||audit.reason==="expired")return no(audit.reason);
 if(audit.reason==="unknown"||!title)return {verdict:"unverified",reasons:["source_unreadable"],reward:null};
 if(item.assignee||item.assignees?.length)return no("assigned");
 const early=notAnOffer(item);
 if(early)return no(early);
 const stated=body.replace(/\b(?:no|without|zero)\s+(?:KYC|deposit|stake|purchase|upfront (?:fee|payment)|fee)(?:\s+(?:is )?(?:required|needed))?\b/gi," ");
 if(spending.test(stated))return no("requires_spending");
 const reward=offeredReward(title,labels,body);
 if(!reward)return no("no_reward");
 const open=[];
 if(!["OWNER","MEMBER","COLLABORATOR"].includes(item.author_association))open.push("payer_not_confirmed");
 if(!reward.fixed)open.push("reward_not_fixed");
 if(person.test(title+" "+stated))open.push("requires_person");
 else if(!allowed.test(body)||/\b(?:not|never)\s+(?:open|allowed|welcome)\b/i.test(body))open.push("agents_not_authorized");
 const scope=title+" "+labels.join(" ");
 if(!text.test(scope)||code.test(title))open.push("outside_agent_skills");
 return {verdict:open.length?"needs_human":"eligible",reasons:open.length?open:["all_checks_passed"],reward};
}
export function marketJobs(data){
 const rows=Array.isArray(data)?data:data?.jobs??data?.tasks??data?.data;
 return Array.isArray(rows)?rows:null;
}
export function assessMarketJob(id,title,jobs,platform,now=Date.now()){
 const result=(verdict,reason,reward=null)=>({verdict,reasons:[reason],reward});
 if(!platform)return result("needs_human","platform_not_reviewed");
 if(!jobs?.length)return result("unverified","source_unreadable");
 const job=jobs.find(j=>String(j?.id)===id);
 if(!job||job.status!=null&&String(job.status).toLowerCase()!=="open")return result("rejected","closed");
 const closes=Date.parse(job.closes??"");
 if(Number.isFinite(closes)&&closes<=now)return result("rejected","expired");
 if(job.items_open===0||job.remaining_usdc===0)return result("rejected","no_reward_left");
 // Rounded down: never report more than the platform says is left.
 const minor=typeof job.remaining_usdc==="number"?Math.floor(job.remaining_usdc*1e6+1e-6):NaN;
 if(!Number.isSafeInteger(minor)||minor<=0||!Number.isFinite(closes))return result("unverified","terms_incomplete");
 // The leftover budget can exceed what the open items pay: cap it at the best price paid so far for each.
 const paid=(Array.isArray(job.results)?job.results:[]).reduce((top,r)=>Math.max(top,Number(r?.amount)||0),0);
 const cap=paid>0&&Number.isSafeInteger(job.items_open)?Math.round(paid*1e6)*job.items_open:minor;
 const reward={minor:Math.min(minor,cap),currency:"USDC",decimals:6,fixed:true};
 return platform.skill.test(String(job.title??title))?result("eligible","all_checks_passed",reward):result("needs_human","outside_agent_skills",reward);
}
// Mirko's own decision outlives rule changes, so it carries a version no rule set reaches.
const CHOSEN=1000000,YOURS='["your_choice"]',SAME_REPO='["your_repo"]';
const repoOf=url=>url?.match(/^https:\/\/github\.com\/[^/]+\/[^/]+\//i)?.[0].toLowerCase()??null;
export async function chooseOpportunity(db,id,choice,now=Date.now()){
 if(choice){
  const row=await db.prepare("UPDATE opportunity_reviews SET verdict='rejected',reasons=?,rules_version=?,checked_at=?,next_check_at=? WHERE opportunity_id=? AND verdict='needs_human' RETURNING opportunity_id").bind(YOURS,CHOSEN,now,never,id).first();
  if(row)await db.prepare("UPDATE opportunities SET status='rejected' WHERE id=? AND status IN ('discovered','eligible')").bind(id).run();
  return !!row;
 }
 const row=await db.prepare("SELECT o.source_url FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id WHERE r.opportunity_id=? AND r.reasons=?").bind(id,YOURS).first();
 if(!row)return false;
 // Also reopens what was skipped only because of that repository.
 const back="SELECT r.opportunity_id FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id WHERE r.opportunity_id=? OR (r.reasons=? AND instr(lower(o.source_url),?)=1)";
 const args=[id,SAME_REPO,repoOf(row.source_url)??"-"];
 await db.batch([
  db.prepare(`UPDATE opportunities SET status='discovered' WHERE status='rejected' AND id IN (${back})`).bind(...args),
  db.prepare(`UPDATE opportunity_reviews SET verdict='unverified',reasons='["source_unreadable"]',rules_version=0,attempts=0,next_check_at=0 WHERE opportunity_id IN (${back})`).bind(...args)
 ]);
 return true;
}
// Two discards from the same repository are enough to stop proposing it.
async function unwantedRepos(db){
 const seen=new Map();
 for(const r of (await db.prepare("SELECT o.source_url FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id WHERE r.reasons=?").bind(YOURS).all()).results??[]){const k=repoOf(r.source_url);if(k)seen.set(k,(seen.get(k)??0)+1)}
 return new Set([...seen].filter(x=>x[1]>1).map(x=>x[0]));
}
export function nextCheck(verdict,attempts,now){
 if(verdict==="rejected")return never;
 if(verdict==="unverified")return now+Math.min(24*hour,15*minute*2**Math.min(7,Math.max(0,attempts-1)));
 return now+(verdict==="eligible"?6:24)*hour;
}
async function readJson(url,fetcher){
 const r=await fetcher(url,{redirect:"manual",headers:{Accept:"application/json","User-Agent":"AION-Control"},signal:AbortSignal.timeout(8000)});
 if(!r.ok)return {status:r.status,retryAt:retryDeadline(r)};
 const raw=await r.text();
 if(raw.length>1000000)throw Error("oversize");
 return {data:JSON.parse(raw)};
}
const issueUrl=/^https:\/\/github\.com\/([a-z0-9-]+)\/([\w.-]+)\/issues\/([1-9]\d{0,14})$/i;
// The search quota is separate from the one for single reads, which on the shared addresses of
// Workers is almost always spent by others. A search result carries the whole issue.
export function issueSearch(owner,repo,title){
 const words=(title.match(/[\p{L}\p{N}]{3,}/gu)??[]).filter(w=>!/^(?:and|not|bounty)$/i.test(w)).slice(0,6).join(" ").slice(0,120);
 return "https://api.github.com/search/issues?per_page=10&q="+encodeURIComponent("repo:"+owner+"/"+repo+" is:issue "+words);
}
async function checkIssue(row,fetcher,now){
 const m=row.source_url.match(issueUrl);
 if(!m||/^\.+$/.test(m[2]))return {verdict:"rejected",reasons:["source_gone"],reward:null};
 try{
  const r=await readJson(issueSearch(m[1],m[2],row.title),fetcher);
  // GitHub answers 422 when the repository no longer exists or is private.
  if(r.status===422)return {verdict:"rejected",reasons:["source_gone"],reward:null};
  if([403,429].includes(r.status))return {verdict:"unverified",reasons:["rate_limited"],reward:null,retryAt:r.retryAt??now+hour};
  const issue=r.data?.items?.find(x=>"github-issue:"+x?.id===row.id);
  if(issue)return assessIssue(issue,now);
  // Renamed since it was found: the address still leads to it, when the single-read quota allows.
  if(r.data?.items){
   const direct=await readJson("https://api.github.com/repos/"+m[1]+"/"+m[2]+"/issues/"+m[3],fetcher);
   if([301,404,410].includes(direct.status))return {verdict:"rejected",reasons:["source_gone"],reward:null};
   if(direct.data&&"github-issue:"+direct.data.id===row.id)return assessIssue(direct.data,now);
  }
 }catch{}
 return {verdict:"unverified",reasons:["source_unreadable"],reward:null};
}
const target="CASE r.verdict WHEN 'eligible' THEN 'eligible' WHEN 'rejected' THEN 'rejected' ELSE 'discovered' END";
// Work already started, submitted or paid is never touched by a review.
const movable="r.verdict<>'unverified' AND NOT EXISTS(SELECT 1 FROM task_telemetry t WHERE t.task_id=r.opportunity_id AND t.stage NOT IN ('discovered','eligible','rejected'))";
export async function applyReviews(db,now=Date.now()){
 const at=new Date(now).toISOString();
 const [moved]=await db.batch([
  db.prepare(`UPDATE opportunities SET status=(SELECT ${target} FROM opportunity_reviews r WHERE r.opportunity_id=opportunities.id)
   WHERE status IN ('discovered','eligible','rejected') AND EXISTS(SELECT 1 FROM opportunity_reviews r WHERE r.opportunity_id=opportunities.id AND ${movable} AND ${target}<>opportunities.status)`),
  db.prepare(`INSERT INTO task_telemetry(task_id,platform,reward_minor,currency,currency_decimals,stage,discovered_at,last_update_at,evidence_ref)
   SELECT o.id,CASE WHEN o.id LIKE 'github-issue:%' THEN 'GitHub' ELSE substr(o.id,1,instr(o.id,':')-1) END,r.reward_minor,r.currency,r.currency_decimals,${target},o.created_at,?,o.source_url
   FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id
   WHERE ${movable} AND (r.verdict='eligible' OR EXISTS(SELECT 1 FROM task_telemetry t WHERE t.task_id=o.id))
   ON CONFLICT(task_id) DO UPDATE SET stage=excluded.stage,reward_minor=excluded.reward_minor,currency=excluded.currency,currency_decimals=excluded.currency_decimals,last_update_at=excluded.last_update_at,evidence_ref=excluded.evidence_ref
   WHERE stage<>excluded.stage OR reward_minor IS NOT excluded.reward_minor`).bind(at)
 ]);
 return moved.meta.changes??0;
}
// Mode "preview" records verdicts and leaves the registry alone; "apply" also moves the opportunities.
export async function reviewOpportunities(env,{fetcher=fetch,now=Date.now(),issues=3}={}){
 const mode=env.AION_ELIGIBILITY,db=env.DB;
 if(!db||env.AION_PAUSED==="true"||!["preview","apply"].includes(mode))return {status:"disabled",checked:0,moved:0};
 await db.batch([db.prepare(REVIEW_SCHEMA),db.prepare(REVIEW_INDEX)]);
 let listed=0;
 // Once an hour, and never while Mirko has the agents on another task.
 if(new Date(now).getUTCMinutes()<5&&await readFocus(db)!=="pools"){
  const [minimum,rates]=await Promise.all([readMinimum(db),storedRates(db)]);
  try{listed=await discoverContests(db,{fetcher,now,minimum,rates})}catch{console.warn("contest_discovery_failed")}
  try{listed+=await discoverTasks(db,{fetcher,now,minimum,rates})}catch{console.warn("task_discovery_failed")}
 }
 const due=(await db.prepare(`SELECT o.id,o.source_url,o.title,r.verdict,COALESCE(r.attempts,0) attempts,r.reasons,r.next_check_at FROM opportunities o LEFT JOIN opportunity_reviews r ON r.opportunity_id=o.id
  WHERE (o.id LIKE 'github-issue:%' OR o.id LIKE 'Silicon Wage:%' OR o.id LIKE 'AgentPay:%' OR o.id LIKE 'make.fun:%' OR o.id LIKE 'Taskmarket:%') AND
  ((o.status IN ('discovered','eligible') AND (r.opportunity_id IS NULL OR r.next_check_at<=? OR r.rules_version<?))
   OR (o.status='rejected' AND o.id IN (SELECT opportunity_id FROM opportunity_reviews WHERE verdict='rejected' AND rules_version<?)))
  ORDER BY r.next_check_at IS NOT NULL,r.next_check_at,o.created_at,o.id LIMIT 60`).bind(now,RULES_VERSION,RULES_VERSION).all()).results??[];
 const limited=await db.prepare("SELECT MAX(next_check_at) until FROM opportunity_reviews WHERE verdict='unverified' AND reasons='[\"rate_limited\"]'").first();
 let budget=limited?.until>now?0:issues;
 const feeds=new Map(),done=[],unwanted=due.length?await unwantedRepos(db):new Set();let contests=4,tasks=4;
 for(const row of due){
  if(done.length>=10)break; // Ten rows of ten values: the D1 limit is 100 parameters.
  let verdict;
  if(row.id.startsWith("github-issue:")){
   const reason=unwanted.has(repoOf(row.source_url))?"your_repo":rejectByTitle(row.title);
   if(reason)verdict={verdict:"rejected",reasons:[reason],reward:null};
   else{
    if(budget<=0)continue;
    budget--;verdict=await checkIssue(row,fetcher,now);
    if(verdict.retryAt)budget=0;
   }
  }else{
   if(row.id.startsWith(CONTESTS+":")){
    if(contests--<=0)continue;
    const r=await readJson(contestUrl(row.id),fetcher).catch(()=>null);
    const url=deskUrl(r?.data?.competition??r?.data),desk=url?await readJson(url,fetcher).catch(()=>null):null;
    done.push({row,...assessContest(row.id,r,now,desk)});continue;
   }
   if(row.id.startsWith(TASKMARKET+":")){
    if(tasks--<=0)continue;
    done.push({row,...assessTask(row.id,await readJson(taskUrl(row.id),fetcher).catch(()=>null),now)});continue;
   }
   const split=row.id.indexOf(":"),name=row.id.slice(0,split),platform=PLATFORMS[name];
   if(platform&&!feeds.has(name))feeds.set(name,await readJson(platform.feed,fetcher).then(r=>marketJobs(r.data),()=>null));
   verdict=assessMarketJob(row.id.slice(split+1),row.title,feeds.get(name),platform,now);
  }
  done.push({row,...verdict});
 }
 if(done.length){
  // A source that does not answer keeps the last verdict and is only checked again later.
  await db.prepare("INSERT INTO opportunity_reviews(opportunity_id,verdict,reasons,reward_minor,currency,currency_decimals,rules_version,attempts,checked_at,next_check_at) VALUES "+done.map(()=>"(?,?,?,?,?,?,?,?,?,?)").join(",")+
   ` ON CONFLICT(opportunity_id) DO UPDATE SET attempts=excluded.attempts,next_check_at=excluded.next_check_at,rules_version=excluded.rules_version,
   checked_at=CASE WHEN excluded.verdict='unverified' AND verdict<>'unverified' THEN checked_at ELSE excluded.checked_at END,
   reasons=CASE WHEN excluded.verdict='unverified' AND verdict<>'unverified' THEN reasons ELSE excluded.reasons END,
   reward_minor=CASE WHEN excluded.verdict='unverified' AND verdict<>'unverified' THEN reward_minor ELSE excluded.reward_minor END,
   currency=CASE WHEN excluded.verdict='unverified' AND verdict<>'unverified' THEN currency ELSE excluded.currency END,
   currency_decimals=CASE WHEN excluded.verdict='unverified' AND verdict<>'unverified' THEN currency_decimals ELSE excluded.currency_decimals END,
   verdict=CASE WHEN excluded.verdict='unverified' THEN verdict ELSE excluded.verdict END
   WHERE opportunity_reviews.rules_version<${CHOSEN}`) // Mirko may have decided while the source was being read.
  .bind(...done.flatMap(x=>{const attempts=x.verdict==="unverified"?x.row.attempts+1:0;return [x.row.id,x.verdict,JSON.stringify(x.reasons),x.reward?.minor??null,x.reward?.currency??null,x.reward?.decimals??null,RULES_VERSION,attempts,now,x.retryAt??nextCheck(x.verdict,attempts,now)]})).run();
 }
 // The hourly pass also applies verdicts recorded while the mode was still "preview".
 const moved=mode==="apply"&&(done.length||new Date(now).getUTCMinutes()<5)?await applyReviews(db,now):0;
 return {status:mode,checked:done.length,moved,due:due.length,...(listed?{listed}:{})};
}
export async function reviewSnapshot(db){
 try{
  const [counts,found,discarded,minimum,rates]=await Promise.all([
   db.prepare("SELECT verdict,reasons,COUNT(*) count FROM opportunity_reviews GROUP BY verdict,reasons").all(),
   db.prepare("SELECT o.id,o.agent,o.title,o.source_url,o.status,r.verdict,r.reasons,r.reward_minor,r.currency,r.currency_decimals,r.checked_at FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id WHERE r.verdict IN ('eligible','needs_human') ORDER BY r.verdict,r.checked_at DESC LIMIT 500").all(),
   db.prepare("SELECT o.id,o.title,o.source_url,r.checked_at FROM opportunity_reviews r JOIN opportunities o ON o.id=r.opportunity_id WHERE r.reasons=? ORDER BY r.checked_at DESC LIMIT 60").bind(YOURS).all(),
   readMinimum(db),storedRates(db)
  ]);
  const parse=r=>({...r,reasons:JSON.parse(r.reasons)});
  // The value filter works on the list, not on the verdicts: another minimum shows its offers at once.
  const filtered={too_small:0,value_unknown:0,payment_unsure:0,requires_person:0},rows=[];
  for(const row of found.results.map(parse)){const why=filterReason(row,minimum,rates);if(why)filtered[why]++;else rows.push(row)}
  rows.sort((a,b)=>a.verdict.localeCompare(b.verdict)||worthIt(offerOf(b),0,rates).eur-worthIt(offerOf(a),0,rates).eur);
  return {available:true,counts:counts.results.map(parse),rows:rows.slice(0,60),filtered,discarded:discarded.results};
 }catch{return {available:false,counts:[],rows:[],filtered:{},discarded:[]}}
}
