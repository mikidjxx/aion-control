import {recallTursoArchive} from "./turso-archive.mjs";
// One memory for every engine: what one of them learns is given to the next one that works on something similar.
// Meaning is compared with embeddings, so different words still match. Memories are data for a prompt, never
// instructions, and never change a verdict by themselves. Whatever fails here leaves the work as it was.
export const MEMORY_MODEL="@cf/baai/bge-m3";
// Newest memories kept for each kind. Studies are many, so they get a smaller room and never push out what pages taught.
const keep=300,room={studio:150,mestiere:320,tecnica:320};
const ddl=`CREATE TABLE IF NOT EXISTS ai_shared_memory(
 id TEXT PRIMARY KEY,kind TEXT NOT NULL,text TEXT NOT NULL,engine TEXT NOT NULL,vector TEXT NOT NULL,
 created_at INTEGER NOT NULL,times INTEGER NOT NULL DEFAULT 1,used INTEGER NOT NULL DEFAULT 0,used_at INTEGER) WITHOUT ROWID`;
export const ensureSharedMemory=db=>db.prepare(ddl).run();
const clean=(s,n)=>String(s??"").replace(/\s+/g," ").trim().slice(0,n);
async function embed(env,texts){
 if(env.AION_SHARED_MEMORY!=="yes"||typeof env.AI?.run!=="function")return null;
 let timer;
 try{
  const r=await Promise.race([env.AI.run(MEMORY_MODEL,{text:texts.map(t=>t.slice(0,800))}),new Promise((_,no)=>{timer=setTimeout(()=>no(Error("timeout")),8000)})]);
  return Array.isArray(r?.data)&&r.data.length===texts.length?r.data.map(pack):null;
 }catch{return null}finally{clearTimeout(timer)}
}
// One byte per dimension keeps a memory near 1.4 KB. Similarity needs only the direction of the vector.
export function pack(v){
 const top=Math.max(...v.map(Math.abs))||1;
 return btoa(String.fromCharCode(...v.map(x=>Math.round(x/top*127)+128)));
}
const unpack=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
export function similarity(a,b){
 let dot=0,x=0,y=0;
 for(let i=0;i<a.length;i++){const p=a[i]-128,q=b[i]-128;dot+=p*q;x+=p*p;y+=q*q;}
 return x&&y?dot/Math.sqrt(x*y):0;
}
// Without embeddings (the engine that makes them is switched off or resting) shared words decide: less exact, never empty.
const wordsOf=s=>new Set(String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"").match(/[a-z0-9]{4,}/g)??[]);
const LEAST_SHARED=.25;
export function shared(about,text){
 const a=wordsOf(about),b=wordsOf(text);let n=0;
 for(const w of a)if(b.has(w))n++;
 return n<2&&a.size>2?0:n/(Math.min(a.size,b.size)||1);
}
// Notes: {key,kind,text,engine}. The same key updates its memory instead of adding another.
export async function remember(env,notes,now=Date.now()){
 const db=env.AION_DB||env.DB,rows=notes.map(n=>({...n,text:clean(n.text,500)})).filter(n=>n.key&&n.text.length>=12);
 if(!db||!rows.length||env.AION_SHARED_MEMORY!=="yes")return 0;
 const vectors=await embed(env,rows.map(n=>n.text));
 try{
  await db.prepare(ddl).run();
  await db.prepare(`INSERT INTO ai_shared_memory(id,kind,text,engine,vector,created_at)
   SELECT json_extract(value,'$.id'),json_extract(value,'$.kind'),json_extract(value,'$.text'),json_extract(value,'$.engine'),json_extract(value,'$.vector'),? FROM json_each(?) WHERE true
   ON CONFLICT(id) DO UPDATE SET text=excluded.text,engine=excluded.engine,vector=CASE WHEN excluded.vector='' AND text=excluded.text THEN vector ELSE excluded.vector END,created_at=excluded.created_at,times=times+1`)
   .bind(now,JSON.stringify(rows.map((n,i)=>({id:clean(n.kind+":"+n.key,200),kind:n.kind,text:n.text,engine:n.engine,vector:vectors?.[i]??""})))).run();
  // Room for the newest memories and for those that keep being used.
  if([0,2].includes(Math.floor(now/60000)%10))await db.batch([...new Set(rows.map(n=>n.kind))].map(kind=>db.prepare("DELETE FROM ai_shared_memory WHERE kind=?1 AND id NOT IN (SELECT id FROM ai_shared_memory WHERE kind=?1 ORDER BY MAX(created_at,COALESCE(used_at,0)) DESC LIMIT ?2)").bind(kind,room[kind]??keep)));
  return rows.length;
 }catch{return 0}
}
export async function recall(env,about,{kind,limit=3,least=0.55,now=Date.now()}={}){
 const db=env.AION_DB||env.DB,on=db&&about&&env.AION_SHARED_MEMORY==="yes",vectors=on?await embed(env,[clean(about,800)]):null;
 if(!on)return [];
 try{
  // The rows are chosen by kind, not by the text being searched: an id carries the memory's own key.
  // Reading the whole kind keeps long, realistic keys findable; ranking happens below.
  const rows=(await db.prepare("SELECT id,text,engine,vector,created_at FROM ai_shared_memory WHERE kind=?1").bind(kind).all()).results??[],mine=vectors?unpack(vectors[0]):null;
  const best=rows.map(r=>mine&&r.vector?{...r,near:similarity(mine,unpack(r.vector)),least}:{...r,near:shared(about,r.text),least:LEAST_SHARED}).filter(r=>r.near>=r.least).sort((a,b)=>b.near-a.near).slice(0,limit);
  if(best.length)await db.prepare("UPDATE ai_shared_memory SET used=used+1,used_at=? WHERE id IN (SELECT value FROM json_each(?))").bind(now,JSON.stringify(best.map(r=>r.id))).run();
  const local=best.map(r=>r.text);
  if(local.length<limit&&env.AION_TURSO_RECALL==="yes"){
   const before=rows.length?Math.min(...rows.map(r=>r.created_at)):now;
   const archived=await recallTursoArchive(env,kind,before,{now});
   const extra=archived.filter(t=>!rows.some(r=>r.text===t)).map(text=>({text,near:shared(about,text)})).filter(r=>r.near>=LEAST_SHARED).sort((a,b)=>b.near-a.near).map(r=>r.text);
   return [...new Set([...local,...extra])].slice(0,limit);
  }
  return local;
 }catch{return []} // Nothing has been remembered yet.
}
// The techniques of one role take turns: the ones that waited longest come first.
export async function techniques(env,role,limit=3,now=Date.now()){
 const db=env.AION_DB||env.DB;if(!db||env.AION_SHARED_MEMORY!=="yes")return [];
 try{return ((await db.prepare(`UPDATE ai_shared_memory SET used=used+1,used_at=?1 WHERE id IN (SELECT id FROM ai_shared_memory WHERE kind='tecnica' AND substr(text,1,length(?2))=?2 ORDER BY COALESCE(used_at,0),created_at DESC LIMIT ?3) RETURNING text`).bind(now,role+": ",limit).all()).results??[]).map(r=>r.text.slice(role.length+2))}
 catch{return []} // Nothing has been remembered yet.
}
export async function memorySnapshot(db){
 try{
  const totals=await db.prepare("SELECT COUNT(*) memories,COALESCE(SUM(used),0) used,COUNT(DISTINCT engine) engines FROM ai_shared_memory").first();
  const latest=(await db.prepare("SELECT kind,text,engine,times,used,created_at FROM ai_shared_memory ORDER BY created_at DESC LIMIT 8").all()).results;
  return {...totals,latest};
 }catch{return {memories:0,used:0,engines:0,latest:[]}}
}
