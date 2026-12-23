// A bounded, durable execution queue. A negative lookup is learning, not income.
const minute=60000;
export const WORK_SCHEMA=`CREATE TABLE IF NOT EXISTS work_item_memory (
 job_id TEXT NOT NULL, item_id TEXT NOT NULL, status TEXT NOT NULL
 CHECK(status IN ('checking','no_match','error','prepared','submission_attempted')),
 attempts INTEGER NOT NULL DEFAULT 0, next_check_at INTEGER NOT NULL,
 updated_at INTEGER NOT NULL, PRIMARY KEY(job_id,item_id)
)`;
export async function initWorkMemory(db){await db.prepare(WORK_SCHEMA).run()}
export function retryDelay(status,attempt){
 if(status==="no_match")return 24*60*minute;
 if(status==="checking")return 10*minute;
 if(status==="error")return Math.min(360,15*2**Math.min(5,Math.max(0,attempt-1)))*minute;
 return 0;
}
const terminal=new Set(["prepared","submission_attempted"]);
export function pickWork(items,history,legacy,now){
 const byId=new Map(history.map(r=>[r.item_id,r])), seen=new Set(), ready=[];
 let skipped=0, deferred=0;
 for(const item of items.slice(0,1000)){
  if(typeof item?.id!=="string"||!item.id||item.id.length>200||seen.has(item.id)||typeof item.input?.name!=="string"||!item.input.name.trim()||item.input.name.length>200||!/^[A-Z]{2}$/.test(item.input.market??""))continue;
  seen.add(item.id);
  const old=byId.get(item.id);
  if(legacy.has(item.id)||terminal.has(old?.status)){skipped++;continue}
  if(old&&old.next_check_at>now){deferred++;continue}
  ready.push({item,attempts:old?.attempts??0,last:old?.updated_at??0});
 }
 ready.sort((a,b)=>a.attempts-b.attempts||a.last-b.last);
 return {ready:ready.map(x=>x.item),deferred,skipped,considered:seen.size};
}
export async function readWorkMemory(db,job){
 const [rows,drafts,attempts]=await Promise.all([
  db.prepare("SELECT item_id,status,attempts,next_check_at,updated_at FROM work_item_memory WHERE job_id=?").bind(job).all(),
  db.prepare("SELECT substr(id,?+1) AS item_id FROM agent_runs WHERE substr(id,1,?)=?").bind(("silicon-draft:"+job+":").length,("silicon-draft:"+job+":").length,"silicon-draft:"+job+":").all(),
  db.prepare("SELECT substr(id,?+1) AS item_id FROM opportunities WHERE substr(id,1,?)=?").bind(("silicon:"+job+":").length,("silicon:"+job+":").length,"silicon:"+job+":").all()
 ]);
 return {history:rows.results??[],legacy:new Set([...(drafts.results??[]),...(attempts.results??[])].map(r=>r.item_id))};
}
export async function claimWork(db,job,item,now){
 const r=await db.prepare(`INSERT INTO work_item_memory(job_id,item_id,status,attempts,next_check_at,updated_at)
 VALUES(?,?,'checking',1,?,?) ON CONFLICT(job_id,item_id) DO UPDATE SET status='checking',attempts=attempts+1,
 next_check_at=excluded.next_check_at,updated_at=excluded.updated_at WHERE work_item_memory.status IN ('checking','no_match','error')
 AND work_item_memory.next_check_at<=? RETURNING attempts`).bind(job,item,now+retryDelay("checking",1),now,now).first();
 return r?.attempts??null;
}
export async function finishWork(db,job,item,attempt,status,now){
 if(!["no_match","error","prepared","submission_attempted"].includes(status))throw Error("Invalid work outcome");
 return db.prepare("UPDATE work_item_memory SET status=?,next_check_at=?,updated_at=? WHERE job_id=? AND item_id=? AND attempts=? AND status='checking'").bind(status,now+retryDelay(status,attempt),now,job,item,attempt).run();
}
export async function workSnapshot(db,now=Date.now()){
 try{
  const result=await db.prepare("SELECT status,COUNT(*) AS count,SUM(attempts) AS attempts,SUM(CASE WHEN status IN ('no_match','error','checking') AND next_check_at<=? THEN 1 ELSE 0 END) AS due FROM work_item_memory GROUP BY status").bind(now).all();
  return {available:true,states:result.results??[],metric:"lookup_outcomes_not_payments"};
 }catch{return {available:false,states:[],metric:"lookup_outcomes_not_payments"}}
}
