import {today} from "./usage-meter.mjs";
// The agents' plan for a day (UTC): each one answers for a target it can move, measured on the registry.
// Targets grow from what was really done. Work that falls behind is passed to an agent already ahead,
// and the first one still answers for it. A plan never authorizes spending, accounts or submissions.
export const AGENTS=["Crypto Work","Node & Network","Dust & Rewards","Test & Earn","Survey Agent"];
export const PLAN_SCHEMA=`CREATE TABLE IF NOT EXISTS day_goals(
 day TEXT NOT NULL,agent TEXT NOT NULL,kind TEXT NOT NULL,target INTEGER NOT NULL CHECK(target>0),done INTEGER NOT NULL DEFAULT 0,
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','met','missed')),helper TEXT,extra INTEGER NOT NULL DEFAULT 0,reason TEXT,
 updated_at INTEGER NOT NULL,PRIMARY KEY(day,agent,kind)) WITHOUT ROWID`;
const length=86400000;
// "pools" work goes on under every task except paid work, as in the scheduler.
export const KINDS={
 pools_found:{tasks:["pools","all"],sql:"SELECT found_by agent,COUNT(*) n FROM pool_candidates WHERE found_at>=? AND found_at<? GROUP BY 1"},
 pools_checked:{tasks:["pools","all"],sql:"SELECT checked_by agent,COUNT(*) n FROM pool_candidates WHERE checked_at>=? AND checked_at<? AND checked_by IS NOT NULL GROUP BY 1"},
 offers_found:{tasks:["paid_work","all"],sql:"SELECT agent,COUNT(*) n FROM opportunities WHERE CAST(strftime('%s',created_at) AS INTEGER)*1000>=? AND CAST(strftime('%s',created_at) AS INTEGER)*1000<? GROUP BY 1"}
};
async function counts(db,from,to){
 const kinds=Object.keys(KINDS);
 try{
  const results=await db.batch(kinds.map(k=>db.prepare(KINDS[k].sql).bind(from,to)));
  return Object.fromEntries(kinds.map((k,i)=>[k,new Map(results[i].results.map(r=>[r.agent,r.n]))]));
 }catch{return null}
}
export async function updatePlan(db,focus,now=Date.now()){
 await db.prepare(PLAN_SCHEMA).run();
 const day=today(now),from=Date.parse(day),yesterday=today(now-length);
 const rows=(await db.prepare("SELECT * FROM day_goals WHERE day>=?").bind(today(now-7*length)).all()).results;
 const done=await counts(db,from,now+1),writes=[];
 if(!done)return {status:"unavailable"};
 const save=g=>writes.push(db.prepare(`INSERT INTO day_goals VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(day,agent,kind) DO UPDATE SET
  target=excluded.target,done=excluded.done,status=excluded.status,helper=excluded.helper,extra=excluded.extra,reason=excluded.reason,updated_at=excluded.updated_at`)
  .bind(g.day,g.agent,g.kind,g.target,g.done,g.status,g.helper??null,g.extra??0,g.reason??null,now));
 // Close what a past day left open, with the reason the next target takes into account.
 const late=rows.filter(g=>g.day<day&&g.status==="open"),last=late.some(g=>g.day===yesterday)?await counts(db,from-length,from):null;
 for(const g of late){
  // A pool checked again today no longer counts for yesterday: keep the higher of the two readings.
  g.done=Math.max(g.done,g.day===yesterday?last?.[g.kind].get(g.agent)??0:0);
  g.status=g.done>=g.target?"met":"missed";
  g.reason=g.status==="met"?null:g.done?"below_target":"nothing_new";
  save(g);
 }
 let plan=rows.filter(g=>g.day===day);
 if(!plan.length){
  const before=await counts(db,now-length,now);
  for(const kind of Object.keys(KINDS)){
   if(!KINDS[kind].tasks.includes(focus))continue;
   for(const agent of AGENTS){
    const past=rows.filter(g=>g.day<day&&g.agent===agent&&g.kind===kind).map(g=>g.done);
    const mean=past.length?past.reduce((a,b)=>a+b,0)/past.length:before?.[kind].get(agent)??0;
    plan.push({day,agent,kind,target:Math.max(1,Math.ceil(mean*1.1)),done:0,status:"open",extra:0});
   }
  }
 }
 for(const g of plan){g.done=done[g.kind]?.get(g.agent)??0;g.status=g.done>=g.target?"met":"open"}
 // From midday on, an agent below half of its expected pace gets one helper, once.
 const elapsed=(now-from)/length,moved=[];
 if(elapsed>=.5)for(const g of plan){
  if(g.status==="met"||g.helper||g.extra||g.done/g.target>=elapsed/2)continue;
  const helper=plan.filter(x=>x.kind===g.kind&&x.status==="met"&&!x.extra).sort((a,b)=>b.done/b.target-a.done/a.target)[0];
  if(!helper)continue;
  const missing=g.target-g.done;
  g.helper=helper.agent;helper.extra=missing;helper.target=helper.done+missing;helper.status="open";
  moved.push({kind:g.kind,from:g.agent,to:helper.agent,amount:missing});
 }
 plan.forEach(save);
 await db.batch(writes);
 return {status:"planned",goals:plan.length,met:plan.filter(g=>g.status==="met").length,moved};
}
// Share of today's work each agent still has to do, for the manager's choice of the next agent.
export async function openShare(db,now=Date.now()){
 try{
  const rows=(await db.prepare("SELECT agent,AVG(1.0-MIN(1.0,1.0*done/target)) share FROM day_goals WHERE day=? GROUP BY agent").bind(today(now)).all()).results??[];
  return new Map(rows.map(r=>[r.agent,r.share]));
 }catch{return new Map()}
}
export async function planSnapshot(db,now=Date.now()){
 try{
  const rows=(await db.prepare("SELECT * FROM day_goals WHERE day>=? ORDER BY day DESC,kind,agent").bind(today(now-6*length)).all()).results??[];
  const past=rows.filter(g=>g.status!=="open"&&g.day<today(now));
  return {today:rows.filter(g=>g.day===today(now)),past:{goals:past.length,met:past.filter(g=>g.status==="met").length}};
 }catch{return {today:[],past:{goals:0,met:0}}}
}
