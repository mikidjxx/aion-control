// Durable, local-only evidence audits. No platform permission, reward or payment is inferred.
const leaseMs=120000,maxAttempts=3;
const actions=new Set(["verify_reward","verify_permission","check_scope"]);
const text=(v,n)=>typeof v==="string"?v.slice(0,n):"";
export async function ensureInternalTasks(db){
 await db.prepare(`CREATE TABLE IF NOT EXISTS internal_tasks(
   id TEXT PRIMARY KEY,agent TEXT NOT NULL,kind TEXT NOT NULL,input TEXT NOT NULL,
   status TEXT NOT NULL DEFAULT 'queued' CHECK(status IN ('queued','running','verified','failed')),
   attempts INTEGER NOT NULL DEFAULT 0,available_at INTEGER NOT NULL,created_at INTEGER NOT NULL,
   finished_at INTEGER,elapsed_ms INTEGER,output TEXT,error TEXT)`).run();
 await db.batch([
  db.prepare("CREATE INDEX IF NOT EXISTS internal_tasks_due ON internal_tasks(status,available_at)"),
  db.prepare("CREATE INDEX IF NOT EXISTS internal_tasks_created ON internal_tasks(created_at)")
 ]);
}
function validAuditInput(items){
 return Array.isArray(items)&&items.length>=1&&items.length<=4&&items.every(x=>x&&
  typeof x.source==="string"&&x.source.length<=80&&typeof x.id==="string"&&x.id.length<=200&&
  typeof x.title==="string"&&x.title.length<=200&&typeof x.url==="string"&&x.url.length<=1000&&
  typeof x.amount==="boolean"&&typeof x.permission==="boolean");
}
export function auditEvidence(items){
 if(!validAuditInput(items))throw Error("invalid audit input");
 const rows=items.map(x=>({source:x.source,id:x.id,title:x.title,url:x.url,
  next:!x.amount?"verify_reward":!x.permission?"verify_permission":"check_scope"}));
 return {count:rows.length,rows,externalSubmissions:0,credited:false};
}
// Independent structural and evidence checks before accepting a task as complete.
export function verifyAudit(items,output){
 if(!validAuditInput(items)||output?.count!==items.length||output?.externalSubmissions!==0||output?.credited!==false||
 !Array.isArray(output.rows)||output.rows.length!==items.length)return false;
 return items.every((x,i)=>{
  const r=output.rows[i];
  return r&&r.source===x.source&&r.id===x.id&&r.title===x.title&&r.url===x.url&&actions.has(r.next)&&
   (x.amount||r.next==="verify_reward")&&(!x.amount||x.permission||r.next==="verify_permission")&&
   (!x.amount||!x.permission||r.next==="check_scope");
 });
}
export async function enqueueEvidenceAudit(db,agent,execution,now=Date.now()){
 const candidates=(execution?.candidates||[]).slice(0,4);
 if(!candidates.length)return false;
 const seen=new Set(),items=[];
 for(const x of candidates){
  let url;
  try{const u=new URL(x.url);if(u.protocol!=="https:"||u.username||u.password||u.href.length>1000)continue;url=u.href;}catch{continue}
  const item={source:text(x.source,80),id:text(x.id,200),title:text(x.title,200),url,amount:x.amountMention===true,permission:x.explicitPermission===true};
  if(!item.id||!item.title||!item.source)continue;
  const key=JSON.stringify([item.source,item.id]);if(seen.has(key))continue;seen.add(key);items.push(item);
 }
 if(!items.length)return false;
 items.sort((a,b)=>a.source.localeCompare(b.source)||a.id.localeCompare(b.id));
 const input=JSON.stringify(items);
 const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(JSON.stringify([agent,items])));
 const id="audit:"+Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("");
 const r=await db.prepare("INSERT OR IGNORE INTO internal_tasks(id,agent,kind,input,available_at,created_at) VALUES(?,?,'evidence_audit',?,?,?)").bind(id,agent,input,now,now).run();
 return r.meta.changes===1;
}
export async function drainInternalTasks(env,{now=Date.now,limit=3,executor=auditEvidence}={}){
 const db=env.DB;
 if(!db||env.AION_PAUSED==="true")return {status:"paused_or_unavailable",processed:0};
 let verified=0,failed=0,processed=0;
 const t=now();
 // Expired final attempts are terminal. Other expired claims can be recovered.
 await db.prepare("UPDATE internal_tasks SET status='failed',finished_at=?,error='lease_expired' WHERE status='running' AND available_at<=? AND attempts>=?").bind(t,t,maxAttempts).run();
 for(let i=0;i<Math.min(5,Math.max(0,limit));i++){
  const start=now();
  const task=await db.prepare(`UPDATE internal_tasks SET status='running',attempts=attempts+1,available_at=?
   WHERE id=(SELECT id FROM internal_tasks WHERE status IN ('queued','running') AND available_at<=?
   AND attempts<? ORDER BY created_at,id LIMIT 1) RETURNING id,kind,input,attempts`)
   .bind(start+leaseMs,start,maxAttempts).first();
  if(!task)break;
  processed++;
  try{
   if(task.kind!=="evidence_audit")throw Error("unsupported task");
   const items=JSON.parse(task.input),output=await executor(items);
   if(!verifyAudit(items,output))throw Error("verification_failed");
   const end=now(),r=await db.prepare("UPDATE internal_tasks SET status='verified',output=?,finished_at=?,elapsed_ms=?,error=NULL WHERE id=? AND attempts=? AND status='running'")
    .bind(JSON.stringify(output),end,Math.max(0,end-start),task.id,task.attempts).run();
   verified+=r.meta.changes??0;
  }catch{
   const end=now(),terminal=task.attempts>=maxAttempts;
   const r=await db.prepare("UPDATE internal_tasks SET status=?,available_at=?,finished_at=?,error='verification_or_execution_failed' WHERE id=? AND attempts=? AND status='running'")
    .bind(terminal?"failed":"queued",end+60000*task.attempts,terminal?end:null,task.id,task.attempts).run();
   failed+=r.meta.changes??0;
  }
 }
 return {status:"complete",processed,verified,failed};
}
export async function internalTaskSnapshot(db,now=Date.now()){
 try{
  const [states,recent]=await Promise.all([
   db.prepare("SELECT status,COUNT(*) count,SUM(attempts) attempts,AVG(elapsed_ms) avg_ms FROM internal_tasks GROUP BY status").all(),
   db.prepare("SELECT id,agent,kind,status,attempts,created_at,finished_at,elapsed_ms,output,error FROM internal_tasks ORDER BY created_at DESC LIMIT 10").all()
  ]);
  return {available:true,states:states.results,recent:recent.results.map(({output,...r})=>{
   let report;try{report=JSON.parse(output)}catch{}
   return {...r,report};
  }),asOf:new Date(now).toISOString()};
 }catch{return {available:false,states:[],recent:[]}}
}
