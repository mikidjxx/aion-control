// Growth of the five agents and the AI engines, measured only from recorded outcomes.
// A period without data stays absent: nothing is interpolated or estimated.
import {careSnapshot} from "./self-care.mjs";
import {teamComparison} from "../manager/team-eval.mjs";
const agents=["Crypto Work","Node & Network","Dust & Rewards","Test & Earn","Survey Agent"];
const days=14,hourlyBelow=3*86400000;
const list=agents.map(a=>"'"+a+"'").join(",");
const json="CASE WHEN json_valid(summary) THEN summary ELSE '{}' END";
// Closed cycles only, under the craft of the studio they worked on; the older ones looked for jobs. Sources and evidence quality are read from each cycle summary.
const cycles=`SELECT COALESCE(json_extract(${json},'$.study.craft'),'Archivio lavori') agent,started_at,status,
 (SELECT COUNT(*) FROM json_each(${json},'$.sources') WHERE json_extract(value,'$.skipped') IS NOT 1) asked,
 (SELECT COUNT(*) FROM json_each(${json},'$.sources') WHERE json_extract(value,'$.ok')=1) answered,
 (SELECT AVG(json_extract(value,'$.quality')) FROM json_each(${json},'$.optional.learning.feedback.sources') WHERE json_extract(value,'$.ok')=1) quality,
 COALESCE(json_extract(${json},'$.optional.learning.feedback.newLeads'),0) leads
 FROM agent_runs WHERE agent IN (${list}) AND started_at>=? AND status<>'running'`;
const sums=["cycles","completed","asked","answered","quality_sum","quality_count","leads"];
function add(map,key,row,labels){
 const x=map.get(key)??{...labels,...Object.fromEntries(sums.map(k=>[k,0]))};
 for(const k of sums)x[k]+=Number(row[k]||0);
 map.set(key,x);
}
const close=map=>[...map.values()].map(({quality_sum,quality_count,...x})=>({...x,quality:quality_count?quality_sum/quality_count:null}));
// How long each engine took to answer the agents in the last day, and why it failed.
export async function engineSpeed(db,now=Date.now()){
 const rows=(await db.prepare(`SELECT json_extract(j.value,'$.provider') engine,json_extract(j.value,'$.status')='advice' ok,json_extract(j.value,'$.elapsedMs') ms,json_extract(j.value,'$.error') error
  FROM agent_runs r,json_each(CASE WHEN json_valid(r.summary) THEN r.summary ELSE '{}' END,'$.optional.freeReason.attempts') j
  WHERE r.started_at>=? AND r.agent IN (${list})`).bind(new Date(now-86400000).toISOString()).all()).results;
 const engines=new Map();
 for(const r of rows){
  if(!r.engine)continue;
  const x=engines.get(r.engine)??{engine:r.engine,calls:0,answered:0,times:[],errors:new Map()};engines.set(r.engine,x);
  x.calls++;
  if(r.ok){x.answered++;if(Number.isFinite(r.ms))x.times.push(r.ms)}else x.errors.set(r.error??"unknown",(x.errors.get(r.error??"unknown")??0)+1);
 }
 const at=(times,p)=>times.length?times[Math.min(times.length-1,Math.ceil(p*times.length)-1)]:null;
 return [...engines.values()].map(({times,errors,...x})=>{times.sort((a,b)=>a-b);
  return {...x,median:at(times,.5),slow:at(times,.95),error:[...errors].sort((a,b)=>b[1]-a[1])[0]?.[0]??null}}).sort((a,b)=>b.answered-a.answered);
}
export async function growthSnapshot(db,now=Date.now()){
 const iso=t=>new Date(t).toISOString(),from=iso(now-days*86400000);
 const first=(await db.prepare(`SELECT MIN(started_at) t FROM agent_runs WHERE agent IN (${list}) AND started_at>=?`).bind(from).first())?.t??null;
 const start=first?Date.parse(first):now,unit=now-start<hourlyBelow?"hour":"day",size=unit==="hour"?13:10,middle=iso(start+(now-start)/2);
 const optional=async statement=>{try{return (await statement().all()).results}catch{return null}};
 // One scan feeds both the timeline and the comparison between the two halves of the period.
 const [rows,usage,tasks,speed,team,skills,care]=await Promise.all([
  db.prepare(`SELECT substr(started_at,1,${size}) bucket,agent,started_at>=? recent,COUNT(*) cycles,SUM(status='research_complete') completed,
   SUM(asked) asked,SUM(answered) answered,SUM(quality) quality_sum,COUNT(quality) quality_count,SUM(leads) leads
   FROM (${cycles}) GROUP BY 1,2,3 ORDER BY 1`).bind(middle,from).all(),
  optional(()=>db.prepare("SELECT day,SUM(ok) ok,SUM(failed) failed,SUM(tokens) tokens FROM ai_daily_usage WHERE day>=? GROUP BY day ORDER BY day").bind(from.slice(0,10))),
  optional(()=>db.prepare(`SELECT substr(strftime('%Y-%m-%dT%H',created_at/1000,'unixepoch'),1,${size}) bucket,SUM(status='verified') verified,SUM(status='failed') failed FROM internal_tasks WHERE created_at>=? GROUP BY 1 ORDER BY 1`).bind(now-days*86400000)),
  engineSpeed(db,now).catch(()=>null),teamComparison(db).catch(()=>null),
  optional(()=>db.prepare("SELECT SUM(status='active') active,COUNT(*) total FROM agent_skills WHERE status<>'retired'")),
  careSnapshot(db).catch(()=>null)
 ]);
 const series=new Map(),halves=new Map();
 for(const r of rows.results){add(series,r.bucket,r,{bucket:r.bucket});add(halves,r.agent+r.recent,r,{agent:r.agent,recent:r.recent});}
 return {asOf:iso(now),days,unit,first,middle:first?middle:null,series:close(series),agents:close(halves),usage,tasks,speed,team,skills:skills?.[0]??null,care};
}
