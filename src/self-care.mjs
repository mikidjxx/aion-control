import {readChoice} from "./tech-scout.mjs";
import {SELF_SCHEMA,tuneRound,tuningSnapshot,readState,settingsAt} from "./self-tuning.mjs";
import {FOCUSES,DEFAULT_FOCUS,activeFocus,poolsOn,readFocus,workOn} from "./focus.mjs";
import {nearLimit} from "./usage-meter.mjs";
// Once an hour AION looks after itself: it notices faults and repairs those it can, tries one better setting at a time,
// turns finished days into short summaries, and after a month removes the runs that repeat another one or found nothing. Nothing here spends, delivers, or enables an engine.
export const CARE_MINUTE=26;
const hour=3600000,day=24*hour;
const SCHEMA=[...SELF_SCHEMA,
 `CREATE TABLE IF NOT EXISTS self_events(id TEXT PRIMARY KEY,kind TEXT NOT NULL,opened_at INTEGER NOT NULL,last_seen_at INTEGER NOT NULL,closed_at INTEGER,action TEXT,detail TEXT NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS run_daily(day TEXT NOT NULL,agent TEXT NOT NULL,job TEXT NOT NULL,runs INTEGER NOT NULL,completed INTEGER NOT NULL,failed INTEGER NOT NULL,
  engine_calls INTEGER NOT NULL,engine_answers INTEGER NOT NULL,engine_seconds REAL NOT NULL,leads INTEGER NOT NULL,PRIMARY KEY(day,agent,job)) WITHOUT ROWID`,
 "CREATE TABLE IF NOT EXISTS history_cleanup(day TEXT PRIMARY KEY,removed INTEGER NOT NULL) WITHOUT ROWID"];
// The task and the settings in use, with one query, at the start of every run.
export async function readControls(db,now=Date.now()){
 const read=async(...more)=>{
  const [f,t,m]=await db.batch(["SELECT focus FROM agent_focus WHERE id=1","SELECT body FROM self_tuning WHERE id=1",...more].map(s=>db.prepare(s)));
  const focus=f.results?.[0]?.focus;
  return {focus:Object.hasOwn(FOCUSES,focus)?focus:DEFAULT_FOCUS,tuning:settingsAt(readState(t.results?.[0]?.body),now),models:readChoice(m?.results?.[0]?.models)};
 };
 // The table of the chosen models appears with the first round of the Technology Scout.
 try{return await read("SELECT models FROM tech_choice WHERE id=1")}catch{}
 try{return await read()}catch{return {focus:await readFocus(db),tuning:settingsAt(readState(null),now),models:null}} // One of the tables does not exist yet.
}
const job="CASE WHEN id LIKE 'cron-%-pools-%' THEN 'pools' WHEN id LIKE 'cron-%' THEN 'agents' WHEN id LIKE 'radar-%' THEN 'radar' WHEN id LIKE 'manager-%' THEN 'manager' ELSE 'other' END";
const summary="CASE WHEN json_valid(summary) THEN summary ELSE '{}' END";
const attempts="json_each("+summary+",'$.optional.freeReason.attempts')";
export function findFaults({jobs,engines},{focus,limited,radar=true}){
 const faults=[],n=(name,key)=>Number(jobs.find(j=>j.job===name)?.[key])||0;
 // Searches stop by themselves near a daily limit: that is not a fault.
 if(limited)faults.push({kind:"daily_limit",detail:{}});
 else for(const name of ["agents",...(radar?["radar"]:[]),...(focus==="paid_work"?[]:["pools"])])if(!n(name,"runs"))faults.push({kind:"clock_stopped",key:name,detail:{job:name}});
 for(const name of ["agents","pools","radar"]){
  const runs=n(name,"runs"),failed=n(name,"failed");
  if(runs>=6&&failed/runs>=.25)faults.push({kind:"many_failures",key:name,detail:{job:name,runs,failed}});
 }
 const calls=engines.reduce((s,e)=>s+e.calls,0),working=engines.filter(e=>e.answers>0).length;
 if(calls>=6&&working<2)faults.push({kind:"engines_down",detail:{calls,working}});
 return faults;
}
export async function watch(db,now,{focus,limited,radar}){
 const since=new Date(now-hour).toISOString();
 const [jobs,engines,open]=await db.batch([
  db.prepare(`SELECT ${job} job,COUNT(*) runs,SUM(status IN ('failed','interrupted')) failed FROM agent_runs WHERE started_at>=? GROUP BY 1`).bind(since),
  db.prepare(`SELECT json_extract(j.value,'$.provider') engine,COUNT(*) calls,SUM(json_extract(j.value,'$.status')='advice') answers
   FROM agent_runs,${attempts} j WHERE started_at>=? GROUP BY 1`).bind(since),
  db.prepare("SELECT id,kind,opened_at,action FROM self_events WHERE closed_at IS NULL")]);
 const faults=findFaults({jobs:jobs.results??[],engines:engines.results??[]},{focus,limited,radar}),known=open.results??[],writes=[],seen=new Set();
 for(const f of faults){
  const name=f.kind+(f.key?":"+f.key:""),old=known.find(e=>e.id.startsWith(name+"@"));
  let action=old?.action??null;
  // Too few engines left: those resting after repeated failures get one more try now. Quota pauses are never lifted.
  if(f.kind==="engines_down"&&!old){action="engines_retried";writes.push(db.prepare("UPDATE ai_provider_backoff SET cooldown_until=0 WHERE reason='repeated_failures' AND cooldown_until>?").bind(now))}
  const id=old?.id??name+"@"+now;seen.add(id);
  writes.push(db.prepare("INSERT INTO self_events VALUES(?,?,?,?,NULL,?,?) ON CONFLICT(id) DO UPDATE SET last_seen_at=excluded.last_seen_at,detail=excluded.detail,action=excluded.action")
   .bind(id,f.kind,now,now,action,JSON.stringify(f.detail)));
 }
 const over=known.filter(e=>!seen.has(e.id));
 for(const e of over)writes.push(db.prepare("UPDATE self_events SET closed_at=? WHERE id=?").bind(now,e.id));
 if(writes.length)await db.batch(writes);
 return {open:faults.map(f=>f.kind),closed:over.length};
}
// Finished days only, each written once. The detailed runs stay where they are.
export async function summarizeDays(db,now){
 const today=new Date(now).toISOString().slice(0,10);
 const due=(await db.prepare(`WITH RECURSIVE d(day) AS (SELECT date(?,'-7 days') UNION ALL SELECT date(day,'+1 day') FROM d WHERE day<date(?,'-1 day'))
  SELECT day FROM d WHERE NOT EXISTS(SELECT 1 FROM run_daily r WHERE r.day=d.day) AND EXISTS(SELECT 1 FROM agent_runs a WHERE a.started_at>=d.day AND a.started_at<date(d.day,'+1 day')) ORDER BY day LIMIT 1`).bind(today,today).first())?.day;
 if(!due)return null;
 await db.prepare(`INSERT OR IGNORE INTO run_daily SELECT ?,agent,${job},COUNT(*),SUM(status='research_complete'),SUM(status IN ('failed','interrupted')),
  COALESCE(SUM((SELECT COUNT(*) FROM ${attempts})),0),COALESCE(SUM((SELECT SUM(json_extract(value,'$.status')='advice') FROM ${attempts})),0),
  COALESCE(SUM((SELECT SUM(json_extract(value,'$.elapsedMs')) FROM ${attempts})),0)/1000.0,COALESCE(SUM(json_extract(${summary},'$.optional.learning.feedback.newLeads')),0)
  FROM agent_runs WHERE started_at>=? AND started_at<date(?,'+1 day') GROUP BY agent,3`).bind(due,due,due).run();
 return due;
}
// Master, 25 December 2026: after 30 days, delete what is repeated or useless. Everything else stays: runs with a result,
// failures, plans, jobs, payments, what the agents learned, and any run whose content is not understood here.
// A day more than 30, because the skills read the last 30 days.
export const KEEP_DAYS=31;
const got=path=>`COALESCE(json_extract(summary,'$.${path}'),0)`;
const empty=`(${got("optional.learning.feedback.newLeads")}+${got("learningFeedback.newLeads")}+${got("publicLeads.inserted")}+${got("outcome.newLeads")}+${got("outcome.verifiedReceipts")}+${got("pools.inserted")}+${got("pools.candidates")}+${got("pools.needsHuman")}+${got("study.verified")}=0
 AND COALESCE(json_array_length(summary,'$.leads'),0)=0 AND COALESCE(json_extract(summary,'$.optional.freeReason.status'),'')<>'advice' AND json_extract(summary,'$.ai.advice') IS NULL)`;
export async function tidyHistory(db,now){
 const last=new Date(now-KEEP_DAYS*day).toISOString(),first=new Date(now-(KEEP_DAYS+3)*day).toISOString();
 // The three days that have just turned old, only runs of the regular clocks and only days already summarised.
 const r=await db.prepare(`WITH old AS (SELECT id,started_at,summary,ROW_NUMBER() OVER(PARTITION BY agent,summary ORDER BY started_at DESC) copy FROM agent_runs
   WHERE started_at>=? AND started_at<? AND status='research_complete' AND (id LIKE 'cron-%' OR id LIKE 'radar-%' OR id LIKE 'manager-%')
   AND substr(started_at,1,10) IN (SELECT day FROM run_daily) AND json_valid(summary) AND json_type(summary)='object'
   AND COALESCE(json_extract(summary,'$.outcome.status'),'') NOT IN ('failed','interrupted') AND json_extract(summary,'$.outcome.error') IS NULL)
  DELETE FROM agent_runs WHERE id IN (SELECT id FROM old WHERE copy>1 OR ${empty} ORDER BY started_at LIMIT 300)`).bind(first,last).run();
 const removed=r.meta?.changes??0;
 if(removed)await db.prepare("INSERT INTO history_cleanup VALUES(?,?) ON CONFLICT(day) DO UPDATE SET removed=removed+excluded.removed").bind(new Date(now).toISOString().slice(0,10),removed).run();
 return {removed};
}
export async function selfCare(env,now=Date.now()){
 const db=env.DB,out={};
 if(env.AION_PAUSED==="true")return {status:"paused"};
 await db.batch(SCHEMA.map(s=>db.prepare(s)));
 const [{focus},limited]=[await readControls(db,now),await nearLimit(db,now)];
 for(const [name,work] of [["watch",()=>watch(db,now,{focus:activeFocus(focus,env),limited,radar:workOn(env)||poolsOn(env)})],["tuning",()=>limited?null:tuneRound(db,now)],["summary",()=>summarizeDays(db,now)],["tidy",()=>limited||![3,4,5,6].includes(new Date(now).getUTCHours())?null:tidyHistory(db,now)]])
  try{out[name]=await work()}catch{out[name]={status:"failed"};console.warn("self_care_failed",name)}
 return out;
}
export async function careSnapshot(db){
 const [events,days,cleanup]=await db.batch([db.prepare("SELECT kind,opened_at,closed_at,action,detail FROM self_events ORDER BY closed_at IS NOT NULL,opened_at DESC LIMIT 8"),
  db.prepare("SELECT day,SUM(runs) runs,SUM(completed) completed,SUM(engine_calls) calls,SUM(engine_answers) answers,SUM(leads) leads FROM run_daily GROUP BY day ORDER BY day DESC LIMIT 7"),db.prepare("SELECT COALESCE(SUM(removed),0) n FROM history_cleanup")]);
 return {removed:cleanup.results?.[0]?.n??0,events:(events.results??[]).map(e=>({...e,detail:JSON.parse(e.detail)})),days:days.results??[],...await tuningSnapshot(db)};
}

