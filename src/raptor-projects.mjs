import {STUDIO_PROJECT_REQUEST_SCHEMA} from "./studio-project-queue.mjs";
// The owner's explicit project commands use the same Studio queue as the dashboard.
// No creative model output is ever interpreted as an action.
export const PROJECT_SCHEMA=[
 "CREATE TABLE IF NOT EXISTS raptor_project_draft(id INTEGER PRIMARY KEY CHECK(id=1),kind TEXT NOT NULL,episodes INTEGER NOT NULL,idea TEXT NOT NULL,updated_at INTEGER NOT NULL)",
 STUDIO_PROJECT_REQUEST_SCHEMA
];
const clean=s=>String(s??"").replace(/\s+/g," ").trim();
const missing=e=>/no such table: (?:raptor_project_draft|studio_project_requests)/i.test(String(e?.message));
async function schema(db,fn){try{return await fn()}catch(e){if(!missing(e))throw e;await db.batch(PROJECT_SCHEMA.map(s=>db.prepare(s)));return fn()}}
const local=(reply,source="progetto")=>({reply,source});
async function draft(db){return schema(db,()=>db.prepare("SELECT kind,episodes,idea FROM raptor_project_draft WHERE id=1").first())}
async function setDraft(db,v,now){
 await schema(db,()=>db.prepare("INSERT INTO raptor_project_draft(id,kind,episodes,idea,updated_at) VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET kind=excluded.kind,episodes=excluded.episodes,idea=excluded.idea,updated_at=excluded.updated_at").bind(v.kind,v.episodes,v.idea,now).run());
}
const seasonType=/^(?:una?\s+|la\s+)?(?:mini[- ]?serie|serie|stagione)(?=\s|[:?!.]|$)/i;
const subject=/^(?:un(?:o|a)?\s+|il\s+|lo\s+|la\s+|l['’]\s*)?(progetto|short|cortometraggio|video|animazione|mini[- ]?serie|serie|stagione)(?=\s|[:?!.]|$)/i;
function brief(raw,defaultKind="short",defaultEpisodes=1){
 let idea=clean(raw),kind=defaultKind,episodes=defaultEpisodes;
 const match=idea.match(subject);
 if(match){kind=seasonType.test(match[0])?"season":match[1].toLowerCase()==="progetto"?defaultKind:"short";idea=idea.slice(match[0].length).trim();episodes=kind==="short"?1:defaultKind==="season"?defaultEpisodes:0}
 if(kind==="season"){
  const n=idea.match(/^(?:da\s+|di\s+)?(\d{1,2})\s+episod[io]\b/i)??idea.match(/\b(\d{1,2})\s+episod[io]\b/i);
  if(n){episodes=Number(n[1]);if(n.index===0)idea=idea.slice(n[0].length)}
 }
 idea=idea.replace(/^\s*[:–—-]\s*/,"").trim();if(/^[?!.]+$/.test(idea))idea="";
 return {kind,episodes,idea};
}
const valid=v=>v.idea.length>=10&&v.idea.length<=1500&&(v.kind==="short"||v.episodes>=3&&v.episodes<=12);
const label=v=>v.kind==="season"?`serie di ${v.episodes} episodi`:"short";
const instructions="Scrivimi il brief (10–1500 caratteri). Esempi: «Avvia uno short: un velociraptor fugge nella grotta…» oppure «Avvia una serie di 6 episodi: …». Puoi anche salvare con /brief e poi dire «avvia il progetto».";
const start=/^(?:(?:per favore|raptor)[, ]+)?(?:(?:puoi|potresti|mi puoi|vorrei che|voglio che)\s+)?(?:avvia(?:re|ssi)?|inizia(?:re|ssi)?|crea(?:re|ssi)?|lancia(?:re|ssi)?|accoda(?:re|ssi)?|produci|produrre|realizza(?:re|ssi)?|fai|fare)\s+(.+)$/i;
const status=/^(?:\/progetti|(?:i miei )?progetti|(?:stato|lista|elenco) (?:dei |del |i )?progett[io]|(?:come va|a che punto [èe]|come procede) (?:il |lo |la )?(?:progetto|short|video|serie))(?:\s*#?(\d+))?\s*[?!.]?$/i;
async function projectRow(db,id){
 return db.prepare("SELECT id,kind,idea,total,stage,made,error FROM studio_stories WHERE id=?").bind(id).first();
}
async function episodeStatus(db,id){
 try{
  const {results}=await db.prepare("SELECT id,title,stage,error FROM studio_episodes WHERE json_extract(body,'$.storia')=? ORDER BY id DESC LIMIT 3").bind(id).all();
  return (results??[]).map(e=>`Episodio #${e.id} · ${e.title??"senza titolo"} · ${e.stage}${e.error?" · "+e.error:""}`).join("\n");
 }catch{return ""}
}
async function mode(db){try{return (await db.prepare("SELECT mode FROM studio_control WHERE id=1").first())?.mode??"auto"}catch{return "non verificata"}}
function describe(s){
 return `#${s.id} · ${s.kind==="season"?"serie":"short"} · ${s.stage} · ${s.made??0}/${s.total} episodi avviati\n${s.idea}${s.error?"\nBlocco: "+s.error:""}`;
}
async function receipt(db,id,env,repeated=false){
 const s=await projectRow(db,id);
 if(!s)return local(`Richiesta #${id} registrata, ma il progetto non è più nel registro. Non è stato duplicato.`,"registro");
 const m=await mode(db);
 const stopped=env.AION_PAUSED==="true"||env.AION_STUDIO==="false"||env.AION_D1_ROUTING!=="yes"||m==="paused"||m==="learning";
 return local([repeated?"Progetto già registrato; nessun duplicato.":"Progetto registrato realmente nella coda dello Studio.",describe(s),await episodeStatus(db,id),`Modalità Studio: ${m}.`,stopped?"Produzione in attesa: verifica pausa, modalità apprendimento o configurazione Studio. Non le ho cambiate.":"Il prossimo turno utile prende il progetto secondo coda, disponibilità e formazione dei ruoli. Non è ancora un video completato.","Tutti i ruoli lavorano sul brief originale e sugli artefatti del progetto. Scrivi «stato progetto #"+id+"» per controllarlo."].filter(Boolean).join("\n"),"azione_studio");
}
async function lookup(db,id){
 if(!id)return null;
 return schema(db,()=>db.prepare("SELECT story_id FROM studio_project_requests WHERE request_id=? AND committed=1").bind(id).first());
}
export async function projectReply({db,env,prompt,requestId,now,createStory}){
 if(!createStory)return null;
 const q=clean(prompt),lower=q.toLowerCase(),s=q.match(status);
 if(s){
  try{
   const rows=s[1]?[await projectRow(db,Number(s[1]))].filter(Boolean):(await db.prepare("SELECT id,kind,idea,total,stage,made,error FROM studio_stories ORDER BY id DESC LIMIT 5").all()).results??[];
   return local(rows.length?["Registro condiviso Studio (non stime):",...await Promise.all(rows.map(async row=>[describe(row),await episodeStatus(db,row.id)].filter(Boolean).join("\n"))),"Modalità: "+await mode(db)].join("\n\n"):"Nessun progetto trovato nel registro.","registro");
  }catch{return local("Registro progetti non disponibile; non posso verificare lo stato.","registro_non_disponibile")}
 }
 if(lower==="/brief"||lower==="/bozza"){
  const d=await draft(db);return local(d?.idea?`Brief salvato · ${label(d)}:\n${d.idea}\nPer avviarlo scrivi «avvia il progetto».`:instructions);
 }
 if(lower==="/annulla bozza"){
  await schema(db,()=>db.prepare("DELETE FROM raptor_project_draft WHERE id=1").run());return local("Bozza annullata. I progetti già registrati non sono stati modificati.");
 }
 const saving=q.match(/^\/brief\s+(.+)$/i);
 if(saving){
  const v=brief(saving[1]);if(!valid(v))return local(instructions);
  await setDraft(db,v,now);return local(`Brief persistente salvato · ${label(v)}:\n${v.idea}\nNon ancora accodato. Scrivi «avvia il progetto» quando vuoi confermare.`);
 }
 const explicit=q.match(/^\/avvia(?:\s+(.*))?$/i),natural=q.match(start);
 const confirm=/^(?:conferma|confermo|avvia|procedi|ok[, ]+procedi)[.!]?$/i.test(q);
 const isStart=!!explicit||!!(natural&&subject.test(natural[1]))||confirm;
 if(!isStart){
  // When the owner asked to start without giving a brief, a follow-up is captured as
  // a draft, not executed. Private memo and queries remain private.
  if(q.startsWith("/")||/\?$/.test(q)||!await draft(db).then(d=>d&& !d.idea))return null;
  const d=await draft(db),v=brief(q,d.kind,d.episodes);
  if(!valid(v))return local(instructions);
  await setDraft(db,v,now);return local(`Ho preparato il brief · ${label(v)}:\n${v.idea}\nScrivi «avvia il progetto» per confermare, oppure /annulla bozza.`);
 }
 const prior=await lookup(db,requestId);
 if(prior)return receipt(db,prior.story_id,env,true);
 const raw=explicit?explicit[1]??"":natural?natural[1]:"";
 let v=brief(raw);
 if(!v.idea||/^(?:salvato|corrente|attuale|di cui parlavamo|di cui abbiamo parlato|di prima|già salvato)[.!?]?$/i.test(v.idea)){
  const d=await draft(db);
  if(d?.idea)v=d;
  else{if(confirm&&!explicit&&!natural)return null;await setDraft(db,{...v,idea:""},now);return local("Posso avviarlo, ma manca il brief. "+instructions)}
 }
 if(!valid(v))return local("Il progetto non è stato accodato. "+instructions);
 // Stable request ID from the caller prevents duplicate writes after a transport retry.
 const id=requestId??crypto.randomUUID();
 try{
  const story=await createStory(db,{idea:v.idea,kind:v.kind,episodes:v.episodes,requestId:id},now);
  // Only clear a consumed draft; don't erase a newer/concurrent draft or an unrelated brief.
  await schema(db,()=>db.prepare("DELETE FROM raptor_project_draft WHERE id=1 AND idea=? AND kind=? AND episodes=?").bind(v.idea,v.kind,v.episodes).run()).catch(()=>{});
  return receipt(db,story,env);
 }catch(e){
  if(e?.message==="Too many ideas")return local("Coda piena (10 progetti in attesa): non ho avviato il progetto. Riprova dopo il completamento di un lavoro.");
  if(e?.message==="Invalid idea")return local("Brief non valido: nessun progetto avviato. "+instructions);
  return local("Creazione non confermata. Controlla /progetti prima di riprovare; il medesimo ID di richiesta non crea duplicati.","azione_incerta");
 }
}
export async function creativeProjectContext(db){
 // Only already-registered production data, never private chat or unfinished draft.
 try{const row=await db.prepare("SELECT id,kind,idea,stage FROM studio_stories WHERE stage IN ('plan','active') ORDER BY id DESC LIMIT 1").first();return row?`Progetto Studio più recente (#${row.id}, ${row.kind}, ${row.stage}), brief originale: ${row.idea}`:""}catch{return ""}
}
