import {ensureSharedMemory} from "../manager/shared-memory.mjs";
import {verifyAudit} from "./internal-tasks.mjs";
// Only committed, independently checked work becomes shared experience. No inference, embeddings or external calls.
const role={idea:"Ricercatore",script:"Sceneggiatore",board:"Disegnatore",sound:"Voce e suono",edit:"Montatore",meta:"Pubblicatore"};
const parse=x=>{try{return JSON.parse(x)}catch{return null}};
const clean=(s,n)=>String(s??"").replace(/\s+/g," ").trim().slice(0,n);
export function auditLesson(row){
 if(row.status!=="verified"||row.kind!=="evidence_audit")return null;
 const items=parse(row.input),output=parse(row.output);
 if(!verifyAudit(items,output))return null;
 const counts={verify_reward:0,verify_permission:0,check_scope:0};
 for(const r of output.rows)counts[r.next]++;
 return {id:"execution:"+row.id,kind:"execution",engine:"local-audit",text:"Audit interno verificato: controllare compenso per "+counts.verify_reward+" elementi, permesso di automatizzare per "+counts.verify_permission+", requisiti e ambito per "+counts.check_scope+". Nessun invio o incasso verificato."};
}
export function studioLessons(row){
 const feedback=parse(row.feedback)??{},checks=parse(row.checks)??{},notes=[];
 for(const [stage,name] of Object.entries(role)){
  const f=feedback[stage],c=checks[stage],lesson=clean(f?.lesson,220);
  if(f?.accepted!==true||!lesson.startsWith("Produzione: correggere e verificare nuovamente ")||!Number.isFinite(c?.voto)||c.voto<6||!c.scritto_da||!c.controllato_da||c.scritto_da===c.controllato_da)continue;
  notes.push({id:"tecnica:production:"+row.id+":"+stage,kind:"tecnica",engine:clean(c.controllato_da,100),text:name+": "+lesson});
 }
 return notes;
}
export async function syncExecutionLessons(env,now=Date.now()){
 const db=env.AION_DB||env.DB;
 if(!db||env.AION_SHARED_MEMORY!=="yes"||env.AION_PAUSED==="true")return 0;
 if((db.used?.queries??0)>39)return 0;
 await ensureSharedMemory(db);
 const notes=[];
 try{
  const {results}=await db.prepare("SELECT id,kind,status,input,output FROM internal_tasks WHERE status='verified' AND finished_at>=? AND NOT EXISTS(SELECT 1 FROM ai_shared_memory m WHERE m.id='execution:'||internal_tasks.id) ORDER BY finished_at DESC LIMIT 8").bind(now-7*86400000).all();
  for(const row of results){const note=auditLesson(row);if(note)notes.push(note);}
 }catch{/* No queue yet. */}
 try{
  const {results}=await db.prepare("SELECT id,json_extract(body,'$.feedback') feedback,json_extract(body,'$.controlli') checks FROM studio_episodes WHERE updated_at>=? AND json_type(body,'$.feedback')='object' ORDER BY updated_at DESC LIMIT 12").bind(now-7*86400000).all();
  for(const row of results)notes.push(...studioLessons(row));
 }catch{/* No production yet. */}
 if(!notes.length)return 0;
 const r=await db.prepare("INSERT OR IGNORE INTO ai_shared_memory(id,kind,text,engine,vector,created_at) SELECT json_extract(value,'$.id'),json_extract(value,'$.kind'),json_extract(value,'$.text'),json_extract(value,'$.engine'),'',? FROM json_each(?)").bind(now,JSON.stringify(notes)).run();
 if(r.meta?.changes)await db.batch([["execution",300],["tecnica",320]].map(([kind,cap])=>db.prepare("DELETE FROM ai_shared_memory WHERE kind=?1 AND id NOT IN (SELECT id FROM ai_shared_memory WHERE kind=?1 ORDER BY MAX(created_at,COALESCE(used_at,0)) DESC,id DESC LIMIT ?2)").bind(kind,cap)));
 return r.meta?.changes??0;
}
