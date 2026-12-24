import {openShare} from "./day-plan.mjs";
// AION central coordinator. Controls internal research scheduling only.
export const MANAGER="AION Manager";
const interval=300000, maxGap=30*60000;
const parse=(s,fallback={})=>{try{return typeof s==="string"?JSON.parse(s):s??fallback}catch{return fallback}};
export function chooseAgent(jobs,rows=[],queue=[],radar=null,time=Date.now(),slot=Math.floor(time/interval),open=new Map()){
 const recent=new Map(), ready=new Map(queue.map(x=>[x.agent,Math.max(0,Number(x.count)||0)]));
 for(const r of rows){
  if(!jobs.some(j=>j[0]===r.agent))continue;
  const old=recent.get(r.agent);
  if(!old||Date.parse(r.started_at)>Date.parse(old.started_at))recent.set(r.agent,r);
 }
 const radarNew=Math.min(5,Math.max(0,Number(parse(radar?.summary).learningFeedback?.newLeads)||0));
 const ranked=jobs.map((j,i)=>{
  const r=recent.get(j[0]),t=Date.parse(r?.started_at),age=Number.isFinite(t)?Math.max(0,time-t):maxGap+interval;
  const running=r?.status==="running"&&age<10*60000;
  const eligible=Math.min(10,ready.get(j[0])||0);
  // Pending evidence gets a bounded bonus; overdue agents take precedence.
  const reward=i===2&&radarNew>0?Math.min(3,radarNew):0;
  // Up to three minutes ahead for the agent furthest from its goals of the day.
  const goals=3*Math.min(1,Math.max(0,open.get(j[0])||0));
  const priority=age/60000+Math.min(6,eligible*2)+reward+goals;
  return {agent:j[0],index:i,ageMinutes:Math.round(age/60000*10)/10,lastStatus:r?.status??"never_run",eligible,radarLeads:reward,goals:Number(goals.toFixed(2)),priority:Number(priority.toFixed(2)),running,overdue:age>=maxGap};
 }).sort((a,b)=>Number(a.running)-Number(b.running)||Number(b.overdue)-Number(a.overdue)||(a.overdue&&b.overdue?b.ageMinutes-a.ageMinutes:b.priority-a.priority)||((a.index-slot%jobs.length+jobs.length)%jobs.length)-((b.index-slot%jobs.length+jobs.length)%jobs.length));
 const chosen=ranked.find(x=>!x.running);
 if(!chosen)return {selected:null,index:null,reason:"all_agents_busy",queue:ranked,observations:rows.length,radarNewLeads:radarNew,externalActions:false,spendAuthorized:false,intervalMinutes:5};
 return {selected:chosen.agent,index:chosen.index,reason:chosen.overdue?"fairness_overdue":chosen.eligible?"eligible_work_priority":chosen.radarLeads?"radar_evidence_priority":"oldest_cycle_with_bounded_priority",queue:ranked,observations:rows.length,radarNewLeads:radarNew,externalActions:false,spendAuthorized:false,intervalMinutes:5};
}
export async function planFleet(db,jobs,time){
 const names=jobs.map(j=>j[0]);
 const [runs,queue,radar,open]=await Promise.all([
 // Pool rounds have a turn of their own every minute: counted here, they made every agent look just served,
 // and the one with eligible offers was chosen every time.
 db.prepare("SELECT agent,status,started_at,finished_at FROM agent_runs WHERE agent IN ("+names.map(()=>"?").join(",")+") AND started_at>=? AND id NOT LIKE '%-pools-%' ORDER BY started_at DESC LIMIT 60").bind(...names,new Date(time-3*3600000).toISOString()).all(),
 db.prepare("SELECT agent,COUNT(*) AS count FROM opportunities WHERE status='eligible' GROUP BY agent").all(),
 db.prepare("SELECT summary,started_at FROM agent_runs WHERE agent='Free Rewards Radar' AND status='research_complete' ORDER BY started_at DESC LIMIT 1").first(),
 openShare(db,time)
 ]);
 const freshRadar=radar&&Math.abs(time-Date.parse(radar.started_at))<30*60000?radar:null;
 return chooseAgent(jobs,runs.results??[],queue.results??[],freshRadar,time,undefined,open);
}
export async function recordManager(db,time,manager){
 const id="manager-"+Math.floor(time/interval), now=new Date().toISOString();
 const claim=await db.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,finished_at,status,summary) VALUES(?,?,?,?,?,?)").bind(id,MANAGER,now,now,"planned",JSON.stringify(manager)).run();
 return claim.meta.changes?id:null;
}
export async function finalizeManager(db,id,manager,outcome){
 if(!id)return;
 await db.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),"research_complete",JSON.stringify({...manager,outcome}),id).run();
}
