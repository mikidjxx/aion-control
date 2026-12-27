// Optional, strictly secondary archive. D1 remains authoritative for agent state, quotas and payments.
// Turso's SQL over HTTP protocol requires only fetch: https://docs.turso.tech/sdk/http/reference
export const TURSO_LIMITS=Object.freeze({batch:32,hourly:1,monthlyCalls:750,monthlyRows:25000,lifetimeEstimatedBytes:200000000,bytesPerRow:4096,recallBatch:48,recallMonthlyCalls:744});
const HOUR=3600000,MAX_RESPONSE=65536;
const SCHEMA=[
 "CREATE TABLE IF NOT EXISTS turso_archive_state(id INTEGER PRIMARY KEY CHECK(id=1), target TEXT NOT NULL, credential TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0, blocked INTEGER NOT NULL DEFAULT 0, month TEXT NOT NULL, calls INTEGER NOT NULL DEFAULT 0, reserved_rows INTEGER NOT NULL DEFAULT 0, estimated_bytes INTEGER NOT NULL DEFAULT 0, attempted_at INTEGER NOT NULL DEFAULT 0, last_ok INTEGER, copied INTEGER NOT NULL DEFAULT 0, skipped INTEGER NOT NULL DEFAULT 0, recall_month TEXT NOT NULL DEFAULT '', recall_calls INTEGER NOT NULL DEFAULT 0, recalled_at INTEGER NOT NULL DEFAULT 0, error TEXT)",
 "CREATE TABLE IF NOT EXISTS turso_archive_seen(id TEXT PRIMARY KEY, target TEXT NOT NULL, source_at INTEGER NOT NULL, times INTEGER NOT NULL) WITHOUT ROWID"
];
const REMOTE_SCHEMA="CREATE TABLE IF NOT EXISTS aion_lessons(id TEXT PRIMARY KEY,kind TEXT NOT NULL,text TEXT NOT NULL,engine TEXT NOT NULL,created_at INTEGER NOT NULL,revision INTEGER NOT NULL)";
const REMOTE_INDEX="CREATE INDEX IF NOT EXISTS aion_lessons_kind_date ON aion_lessons(kind,created_at DESC)";
const allowedKinds=new Set(["mestiere","tecnica","pagina"]);
const monthOf=now=>new Date(now).toISOString().slice(0,7);
const digest=async s=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s))),n=>n.toString(16).padStart(2,"0")).join("");
function targetOf(value){
 try{
  if(typeof value!=="string"||value.length>512||value!==value.trim())return null;
  const u=new URL(value.replace(/^(?:libsql|turso):\/\//,"https://"));
  if(u.protocol!=="https:"||!/^[-a-z0-9]+(?:\.[-a-z0-9]+)*\.turso\.io$/.test(u.hostname)||u.username||u.password||u.port||u.pathname!=="/"||u.search||u.hash)return null;
  return u.origin;
 }catch{return null}
}
function config(env){
 const origin=targetOf(env.AION_TURSO_URL),token=env.AION_TURSO_TOKEN;
 const tokenPresent=typeof token==="string"&&token.length>0&&token.length<=8192&&!/[\x00-\x20\x7f]/.test(token);
 const confirmed=env.AION_TURSO_ZERO_SPEND==="confirmed";
 return {origin,token:tokenPresent?token:null,tokenPresent,confirmed,enabled:!!origin&&tokenPresent&&confirmed&&env.AION_SHARED_MEMORY==="yes"&&env.AION_PAUSED!=="true"&&env.AION_TURSO_ENABLED!=="false"};
}
const value=x=>typeof x==="number"?{type:"integer",value:String(x)}:{type:"text",value:String(x)};
const statement=(sql,args=[])=>({type:"execute",stmt:{sql,args:args.map(value)}});
const error=(code,blocked=false)=>Object.assign(Error(code),{blocked});
async function body(r){
 if(Number(r.headers.get("content-length"))>MAX_RESPONSE)throw error("response_too_large");
 const reader=r.body?.getReader();if(!reader)throw error("invalid_response");
 const chunks=[];let n=0;
 try{while(true){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>MAX_RESPONSE)throw error("response_too_large");chunks.push(value)}}
 finally{await reader.cancel().catch(()=>{})}
 const b=new Uint8Array(n);let at=0;for(const c of chunks){b.set(c,at);at+=c.length}
 try{return JSON.parse(new TextDecoder().decode(b))}catch{throw error("invalid_response")}
}
async function pipeline(c,sql,fetcher){
 const r=await fetcher(c.origin+"/v2/pipeline",{method:"POST",redirect:"error",signal:AbortSignal.timeout(12000),
  headers:{Authorization:"Bearer "+c.token,"Content-Type":"application/json"},body:JSON.stringify({requests:[...sql,{type:"close"}]})});
 if(!r.ok)throw error("HTTP "+r.status,[401,402,403,429].includes(r.status));
 const response=await body(r),results=response?.results;
 if(!Array.isArray(results)||results.length!==sql.length+1)throw error("invalid_response");
 for(const [i,x] of results.entries()){
  if(x?.type==="error"){
   const code=String(x.error?.code??"").toUpperCase(),message=String(x.error?.message??"");
   // Do not write server responses to logs: they may include statements or credentials.
   if(/QUOTA|LIMIT|BILLING|PAYMENT|AUTH|BLOCK|RATE/.test(code)||/quota|billing|payment required|usage limit|blocked/i.test(message))throw error("remote_quota_or_access_block",true);
   throw error("remote_statement_failed");
  }
  if(x?.type!=="ok"||x.response?.type!==(i===sql.length?"close":"execute"))throw error("invalid_response");
 }
 return results.slice(0,-1).map(x=>x.response.result);
}
async function probe(c,fetcher){
 const id="aion_connectivity_probe_v1",time=1;
 const r=await pipeline(c,[statement(REMOTE_SCHEMA),statement(REMOTE_INDEX),
  statement("INSERT INTO aion_lessons VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET text=excluded.text",[id,"probe","42","diagnostic",time,1]),
  statement("SELECT text FROM aion_lessons WHERE id=?",[id]),statement("DELETE FROM aion_lessons WHERE id=?",[id])],fetcher);
 if(r[3]?.rows?.[0]?.[0]?.type!=="text"||r[3].rows[0][0].value!=="42"||r[4]?.affected_row_count!==1)throw error("roundtrip_invalid");
}
// Only knowledge from public web sources. Raw URLs and external identifiers are never exported.
// This is a conservative filter, not a proof of anonymisation; the free archive is opt-in.
function safeText(t){
 return typeof t==='string'&&!(t.length<12||t.length>500||/https?:\/\/|[\w.%+-]+@[\w.-]+\.[a-z]{2,}|0x[0-9a-f]{12,}|\b(?:bc1|[13])[a-z0-9]{25,62}\b|\b(?:sk|tvly|fc|ghp|github_pat)[-_][a-z0-9_-]{8,}|\b[A-Z0-9_-]{30,}\b|(?:\d[ -]?){12,}|\b(?:api[ _-]?key|password|private key|seed phrase|bearer|iban|codice fiscale|secret|token)\b/i.test(t));
}
export function publicLesson(row){
 if(!allowedKinds.has(row?.kind)||typeof row.id!=="string"||typeof row.text!=="string"||!Number.isSafeInteger(row.created_at)||!Number.isSafeInteger(row.times)||row.times<1)return false;
 const source=row.id.match(/https?:\/\/[^\s]+$/i)?.[0];if(!source)return false;
 try{const u=new URL(source);if(u.username||u.password||u.port||!u.hostname.includes(".")||/^(?:\d+\.)|(?:\.local|\.internal|\.localhost|\.test|\.invalid)$/.test(u.hostname))return false}catch{return false}
 if(!safeText(row.text))return false;
 return /^[a-z0-9._:/-]{1,120}$/i.test(row.engine??"");
}
async function setup(db,target,credential,now){
 await db.batch(SCHEMA.map(s=>db.prepare(s)));
 await db.prepare(`INSERT INTO turso_archive_state(id,target,credential,month) VALUES(1,?,?,?)
 ON CONFLICT(id) DO UPDATE SET target=excluded.target,credential=excluded.credential,verified=0,blocked=0,error=NULL,
 copied=CASE WHEN target=excluded.target THEN copied ELSE 0 END,skipped=CASE WHEN target=excluded.target THEN skipped ELSE 0 END
 WHERE credential<>excluded.credential AND attempted_at<=?`).bind(target,credential,monthOf(now),now-HOUR).run();
 return db.prepare("SELECT * FROM turso_archive_state WHERE id=1").first();
}
// A failed or ambiguous network request consumes the same reservation. No retry in the same hour.
async function reserve(db,credential,now,rows){
 const month=monthOf(now),cost=rows*TURSO_LIMITS.bytesPerRow;
 const r=await db.prepare(`UPDATE turso_archive_state SET month=?,calls=CASE WHEN month=? THEN calls+1 ELSE 1 END,
 reserved_rows=CASE WHEN month=? THEN reserved_rows+? ELSE ? END,estimated_bytes=estimated_bytes+?,attempted_at=?
 WHERE id=1 AND credential=? AND blocked=0 AND attempted_at<=?
 AND (CASE WHEN month=? THEN calls ELSE 0 END)<?
 AND (CASE WHEN month=? THEN reserved_rows ELSE 0 END)+?<=?
 AND estimated_bytes+?<=?`).bind(month,month,month,rows,rows,cost,now,credential,now-HOUR,month,TURSO_LIMITS.monthlyCalls,month,rows,TURSO_LIMITS.monthlyRows,cost,TURSO_LIMITS.lifetimeEstimatedBytes).run();
 return r.meta?.changes===1;
}
const codeOf=e=>/^(HTTP [0-9]{3}|response_too_large|invalid_response|roundtrip_invalid|remote_quota_or_access_block|remote_statement_failed|invalid_write_count)$/.test(e?.message??"")?e.message:"archive_transport_or_storage_error";
async function failure(db,credential,e){
 const code=codeOf(e);
 await db.prepare("UPDATE turso_archive_state SET blocked=MAX(blocked,?),error=? WHERE id=1 AND credential=?").bind(Number(!!e?.blocked),code,credential).run();
 return {status:e?.blocked?"blocked":"failed",error:code};
}
async function markSeen(db,target,rows){
 if(!rows.length)return;
 await db.prepare(`INSERT INTO turso_archive_seen(id,target,source_at,times)
 SELECT json_extract(value,'$.id'),?,json_extract(value,'$.created_at'),json_extract(value,'$.times') FROM json_each(?) WHERE 1
 ON CONFLICT(id) DO UPDATE SET target=excluded.target,source_at=excluded.source_at,times=excluded.times`).bind(target,JSON.stringify(rows.map(r=>({id:r.id,created_at:r.created_at,times:r.times})))).run();
}
export async function syncTursoArchive(env,{now=Date.now(),fetcher=fetch,diagnosticOnly=false}={}){
 const c=config(env),db=env.DB;
 if(!c.enabled||!db)return {status:"disabled"};
 const target=await digest(c.origin),credential=await digest(c.origin+"\n"+c.token+"\n"+String(env.AION_TURSO_RESET??""));
 const st=await setup(db,target,credential,now);
 if(st.credential!==credential)return {status:"waiting"};
 if(st.blocked)return {status:"blocked"};
 if(diagnosticOnly&&st.verified)return {status:"verified"};
 if(st.attempted_at>now-HOUR)return {status:"waiting"};
 if(!st.verified){
  if(!await reserve(db,credential,now,2))return {status:"budget_or_busy"};
  try{await probe(c,fetcher);await db.prepare("UPDATE turso_archive_state SET verified=1,last_ok=?,error=NULL WHERE credential=?").bind(now,credential).run();return {status:"verified"}}
  catch(e){return failure(db,credential,e)}
 }
 let candidates;
 try{
  // Existing local memory remains unchanged. Only the small seen-marker ledger is pruned.
  await db.prepare("DELETE FROM turso_archive_seen WHERE NOT EXISTS(SELECT 1 FROM ai_shared_memory m WHERE m.id=turso_archive_seen.id)").run();
  candidates=(await db.prepare(`SELECT m.id,m.kind,m.text,m.engine,m.created_at,m.times FROM ai_shared_memory m
 LEFT JOIN turso_archive_seen a ON a.id=m.id AND a.target=? AND a.source_at=m.created_at AND a.times=m.times
 WHERE a.id IS NULL AND m.kind IN ('mestiere','tecnica','pagina')
 ORDER BY m.created_at,m.id LIMIT ?`).bind(target,TURSO_LIMITS.batch).all()).results??[];
 }catch(e){if(/no such table: ai_shared_memory/i.test(String(e?.message)))return {status:"empty"};throw e}
 if(!candidates.length)return {status:"empty"};
 const eligible=candidates.filter(publicLesson),excluded=candidates.filter(x=>!publicLesson(x));
 // Reserve even for a batch containing only skipped records, so duplicate crons cannot run the batch twice.
 if(!await reserve(db,credential,now,eligible.length))return {status:"budget_or_busy"};
 try{
  if(eligible.length){
   const rows=await Promise.all(eligible.map(async r=>[await digest(r.id),r.kind,r.text,r.engine,r.created_at,r.times]));
   const sql="INSERT INTO aion_lessons(id,kind,text,engine,created_at,revision) VALUES "+rows.map(()=>"(?,?,?,?,?,?)").join(",")+" ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,text=excluded.text,engine=excluded.engine,created_at=excluded.created_at,revision=excluded.revision WHERE excluded.created_at>aion_lessons.created_at OR (excluded.created_at=aion_lessons.created_at AND excluded.revision>=aion_lessons.revision)";
   const [result,proof]=await pipeline(c,[statement(sql,rows.flat()),statement("SELECT id,created_at,revision FROM aion_lessons WHERE id IN ("+rows.map(()=>"?").join(",")+")",rows.map(r=>r[0]))],fetcher);
   if(!Number.isSafeInteger(result?.affected_row_count)||result.affected_row_count<0||result.affected_row_count>rows.length||!Array.isArray(proof?.rows))throw error("invalid_write_count");
   const confirmed=new Map(proof.rows.map(r=>[r[0]?.value,[Number(r[1]?.value),Number(r[2]?.value)]]));
   if(!rows.every(([id,,,,at,revision])=>{const [a,v]=confirmed.get(id)??[];return Number.isSafeInteger(a)&&Number.isSafeInteger(v)&&(a>at||a===at&&v>=revision)}))throw error("invalid_write_count");
  }
  await markSeen(db,target,candidates);
  await db.prepare("UPDATE turso_archive_state SET copied=copied+?,skipped=skipped+?,last_ok=?,error=NULL WHERE credential=?").bind(eligible.length,excluded.length,now,credential).run();
  return {status:"synced",copied:eligible.length,skipped:excluded.length};
 }catch(e){return failure(db,credential,e)}
}
// Opt-in second-stage recall: no prompt, topic words, identity, or local query is sent to Turso.
// Look only at a bounded page older than the local working set; relevance is computed locally.
export async function recallTursoArchive(env,kind,before,{now=Date.now(),fetcher=fetch}={}){
 const c=config(env),db=env.DB;
 if(env.AION_TURSO_RECALL!=="yes"||!c.enabled||!db||!allowedKinds.has(kind)||!Number.isSafeInteger(before)||(db.used?.queries??0)>34)return [];
 try{
  const credential=await digest(c.origin+"\n"+c.token+"\n"+String(env.AION_TURSO_RESET??"")),month=monthOf(now);
  const r=await db.prepare(`UPDATE turso_archive_state SET recall_month=?,recall_calls=CASE WHEN recall_month=? THEN recall_calls+1 ELSE 1 END,recalled_at=?
   WHERE credential=? AND verified=1 AND blocked=0 AND recalled_at<=? AND (CASE WHEN recall_month=? THEN recall_calls ELSE 0 END)<?`).bind(month,month,now,credential,now-HOUR,month,TURSO_LIMITS.recallMonthlyCalls).run();
  if(!r.meta?.changes)return [];
  try{
   const [result]=await pipeline(c,[statement("SELECT text FROM aion_lessons WHERE kind=? AND created_at<? ORDER BY created_at DESC LIMIT ?",[kind,before,TURSO_LIMITS.recallBatch])],fetcher);
   if(!Array.isArray(result?.rows)||result.rows.length>TURSO_LIMITS.recallBatch)throw error("invalid_response");
   return result.rows.map(row=>row[0]?.type==="text"?row[0].value:null).filter(safeText);
  }catch(e){if(e?.blocked)await failure(db,credential,e);return []}
 }catch{return []}
}
export async function tursoSnapshot(env,now=Date.now()){
 const c=config(env),out={provider:"turso",configured:!!c.origin&&c.tokenPresent,freeConfirmed:c.confirmed,enabled:c.enabled,state:!c.origin||!c.tokenPresent?"not_configured":!c.confirmed?"awaiting_free_confirmation":!c.enabled?"disabled":"waiting_diagnostic",limits:TURSO_LIMITS,monthlyCalls:0,monthlyReservedRows:0,estimatedBytes:0,copied:0,skipped:0,recallEnabled:env.AION_TURSO_RECALL==="yes",recallCalls:0};
 if(!c.enabled||!env.DB)return out;
 try{
  const s=await env.DB.prepare("SELECT * FROM turso_archive_state WHERE id=1").first();
  if(!s||s.credential!==await digest(c.origin+"\n"+c.token+"\n"+String(env.AION_TURSO_RESET??"")))return out;
  return {...out,state:s.blocked?"blocked":s.error?"failed":s.verified?"verified":"waiting_diagnostic",monthlyCalls:s.month===monthOf(now)?s.calls:0,monthlyReservedRows:s.month===monthOf(now)?s.reserved_rows:0,estimatedBytes:s.estimated_bytes,copied:s.copied,skipped:s.skipped,recallCalls:s.recall_month===monthOf(now)?s.recall_calls:0,lastAttempt:s.attempted_at||null,lastSuccess:s.last_ok,error:s.error};
 }catch{return out}
}
