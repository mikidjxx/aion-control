// Pannello di controllo AION: l'obiettivo è fare video direttamente, importarli e pubblicarli.
// Le IA che non fanno video non lavorano più da sole: restano spente finché Master non le riaccende a mano.
// Hugging Face e simili sono percorsi secondari: partono solo con una combo manuale di finalizzazione.
import {PART_BYTES,MOST_BYTES,videoLink} from "./studio-release.mjs";
import {videoCapacity,FILM_BUDGET} from "./studio-kv-budget.mjs";
export const CONTROL_PATH="/api/control-panel";
export const IMPORT_PART_PATH="/api/video-imports/part";
export const IMPORT_PATH="/api/video-imports";
export const ENGINE25D_PATH="/api/engine-25d";

// Dove si fanno i video, in ordine di preferenza. "direct" = produce il file video, non solo testo o immagini.
export const VIDEO_SOURCES=[
 {id:"muse",name:"Muse (qui, con AION)",kind:"direct",state:"ready",
  how:"Chiedi il video ad AION in chat: lo genera, lo corregge e te lo consegna. Poi importalo qui sotto con la sua scheda.",
  importHint:"Salva il file dal telefono o dal PC, poi registralo nell'Import center con titolo e sorgente Muse."},
 {id:"engine25d",name:"Motore 2.5D autonomo",kind:"direct",state:"ready",
  how:"Gira in locale senza chiavi né servizi esterni: studio/autonomous_25d.py disegna, anima e monta da solo.",
  importHint:"Il file prodotto si registra da solo nella coda quando il runner locale lo consegna, oppure importalo a mano."},
 {id:"chatgpt",name:"ChatGPT",kind:"direct",state:"locked",
  how:"Se sblocchi la generazione video su ChatGPT, fai il video lì con lo stesso prompt e scarica il file.",
  importHint:"Importa il file scaricato indicando sorgente ChatGPT: titolo, durata e canali si scelgono qui."},
 {id:"claude",name:"Claude",kind:"direct",state:"locked",
  how:"Se sblocchi un percorso video su Claude, genera lì e scarica il file finito.",
  importHint:"Importa il file scaricato indicando sorgente Claude, come per ChatGPT."},
 {id:"upload",name:"File già pronto",kind:"direct",state:"ready",
  how:"Qualsiasi video già sul telefono o sul PC (anche public/videos/ nel repository) entra dalla stessa porta.",
  importHint:"Registra nome file o URL pubblico: la pubblicazione sui canali usa quell'indirizzo."}
];

// Percorsi secondari: mai automatici, mai da orologio. Partono solo se Master preme la combo.
export const SECONDARY_COMBOS=[
 {id:"hf-ltx-finalize",name:"Combo HF · LTX finalizza",provider:"huggingface",automatic:false,manualOnly:true,
  does:"Ultimo passaggio di movimento su una scena già approvata, con Hugging Face LTX. Una scena alla volta, su richiesta.",
  needs:"HF_TOKEN e una scena approvata da Master."},
 {id:"hf-draw-finalize",name:"Combo HF · disegno finalizza",provider:"huggingface",automatic:false,manualOnly:true,
  does:"Ridipinge un singolo disegno bocciato con FLUX su Hugging Face, solo quando Master lo chiede.",
  needs:"HF_TOKEN e il disegno da rifare."},
 {id:"horde-draw-finalize",name:"Combo Horde · disegno finalizza",provider:"ai_horde",automatic:false,manualOnly:true,
  does:"Un disegno sostitutivo via AI Horde, in coda volontaria, solo su richiesta manuale.",
  needs:"Nessuna chiave; tempi lunghi e incerti."},
 {id:"modal-25d-finalize",name:"Combo Modal · scena 2.5D",provider:"modal",automatic:false,manualOnly:true,
  does:"Manda una singola scena 2.5D pesante a Modal invece che al motore autonomo locale.",
  needs:"Credenziali Modal già configurate nel Worker."}
];

// IA spente dal nuovo obiettivo: non fanno video direttamente, quindi non devono consumare giri automatici.
// Restano nel codice e si riaccendono a mano cambiando il flag indicato; niente viene cancellato.
export const DISABLED_AI=[
 {id:"text-engines",name:"Motori di testo (Groq, OpenRouter, Z.ai, SEA-LION, Requesty, Kilo, Inferaft, OVHcloud, BlockRun)",flag:"AION_TEXT_ENGINES",reason:"Scrivono testo, non fanno video."},
 {id:"workers-ai",name:"Workers AI (testo e disegno)",flag:"AION_AI_ENABLED",reason:"Già spenta per protezione costi; il disegno non è video diretto."},
 {id:"horde-auto",name:"AI Horde automatica",flag:"AION_HORDE_ENABLED",reason:"Solo combo manuale di finalizzazione."},
 {id:"pixelster-auto",name:"PixelSter automatica",flag:"AION_PIXELSTER_ENABLED",reason:"Immagini, non video diretto."},
 {id:"sogni-auto",name:"Sogni automatica",flag:"AION_SOGNI_AUTO",reason:"Immagini, non video diretto."},
 {id:"provider-scout",name:"Ricerca nuove IA e retest modelli",flag:"AION_PUBLIC_MODEL_RETEST",reason:"Diagnostica continua senza video: dispendiosa e inutile."},
 {id:"deep-study",name:"Studio profondo e allenamento ruoli",flag:"AION_DEEP_STUDY",reason:"Formazione automatica: non produce video."},
 {id:"work-search",name:"Ricerca lavori, pool e premi",flag:"AION_WORK_SEARCH",reason:"Fuori obiettivo; già spenta."},
 {id:"aionc",name:"AIONC e pagamenti",flag:"AION_AIONC",reason:"Fuori obiettivo; già spenta."}
];

export const CHANNELS_PANEL=[
 {id:"youtube",name:"YouTube",via:"Buffer"},
 {id:"tiktok",name:"TikTok",via:"Buffer"},
 {id:"instagram",name:"Instagram Reels",via:"Buffer"}
];

export const ENGINE25D={
 name:"Motore 2.5D autonomo AION",
 entry:"studio/autonomous_25d.py",
 needs:"Solo Python con Pillow e numpy, più ffmpeg. Nessuna chiave, nessun servizio esterno, nessuna spesa.",
 does:[
  "Genera la scena da titolo e battute: sfondo a strati con parallasse, AION pupino animato, bolle di testo, particelle e camera che si muove.",
  "Monta il video verticale con musica procedurale e lo consegna come mp4 pronto da importare.",
  "Accetta parametri: durata, formato, umore, battute, seme, velocità camera, nebbia e scintille."
 ],
 parameters:[
  {id:"title",label:"Titolo",type:"text",default:"AION presenta"},
  {id:"lines",label:"Battute (una per riga)",type:"lines",default:["Ciao! Sono AION.","Oggi facciamo un video.","Pronti? Via!"]},
  {id:"duration",label:"Durata (secondi)",type:"number",min:3,max:60,default:12},
  {id:"mood",label:"Umore",type:"choice",options:["giorno","tramonto","notte","festa"],default:"giorno"},
  {id:"seed",label:"Seme",type:"number",min:0,max:999999,default:7},
  {id:"camera",label:"Camera",type:"choice",options:["lenta","normale","veloce"],default:"normale"},
  {id:"fog",label:"Nebbia (0-1)",type:"number",min:0,max:1,default:0.15},
  {id:"sparks",label:"Scintille",type:"number",min:0,max:300,default:80}
 ]
};

const headers={"Cache-Control":"no-store"};
const reply=(body,status=200)=>Response.json(body,{status,headers});
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const authed=(env,request)=>!!env.AION_VIEW_TOKEN&&request.headers.get("Authorization")==="Bearer "+env.AION_VIEW_TOKEN;

export const CONTROL_SCHEMA=[
 `CREATE TABLE IF NOT EXISTS video_imports(id INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,title TEXT NOT NULL,
  url TEXT,filename TEXT,bytes INTEGER,seconds REAL,note TEXT,version TEXT,got INTEGER NOT NULL DEFAULT 0,
  stored INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'imported',
  created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS channel_queue(id INTEGER PRIMARY KEY AUTOINCREMENT,import_id INTEGER NOT NULL,
  channel TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'queued',error TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
  UNIQUE(import_id,channel))`,
 `CREATE TABLE IF NOT EXISTS engine25d_jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,params TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'queued',result TEXT,error TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`
];
export async function ensureControlSchema(db){await db.batch(CONTROL_SCHEMA.map(s=>db.prepare(s)))}

export function validateImport(x){
 const source=word(x?.source,30),title=word(x?.title,140);
 if(!VIDEO_SOURCES.some(s=>s.id===source))throw Error("Invalid source");
 if(!title)throw Error("Invalid title");
 let url=null;
 if(x?.url){try{const u=new URL(String(x.url));if(u.protocol!=="https:")throw Error();url=u.href.slice(0,600)}catch{throw Error("Invalid url")}}
 const filename=x?.filename?word(x.filename,180):null;
 if(!url&&!filename)throw Error("Missing video");
 const bytes=x?.bytes==null?null:Number(x.bytes),seconds=x?.seconds==null?null:Number(x.seconds);
 if(bytes!=null&&(!Number.isSafeInteger(bytes)||bytes<1||bytes>500*1048576))throw Error("Invalid bytes");
 if(seconds!=null&&(!(seconds>0&&seconds<=3600)))throw Error("Invalid seconds");
 return {source,title,url,filename,bytes,seconds,note:word(x?.note,400)||null};
}

export async function registerImport(db,x,now=Date.now()){
 const v=validateImport(x);await ensureControlSchema(db);
 const row=await db.prepare("INSERT INTO video_imports(source,title,url,filename,bytes,seconds,note,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?) RETURNING id")
  .bind(v.source,v.title,v.url,v.filename,v.bytes,v.seconds,v.note,now,now).first();
 return {id:row.id,...v,state:"imported"};
}

// Accoda la pubblicazione. Senza canale collegato la coda lo dice chiaro: non finge mai un invio riuscito.
export async function enqueuePublish(db,x,env={},now=Date.now()){
 const importId=Number(x?.import_id),channels=Array.isArray(x?.channels)?x.channels:[];
 if(!Number.isInteger(importId)||importId<1)throw Error("Invalid import");
 const wanted=[...new Set(channels.map(c=>word(c,30)))].filter(c=>CHANNELS_PANEL.some(k=>k.id===c));
 if(!wanted.length)throw Error("Invalid channels");
 await ensureControlSchema(db);
 const found=await db.prepare("SELECT id,url,filename,stored FROM video_imports WHERE id=?").bind(importId).first();
 if(!found)throw Error("Import not found");
 const connected=!!env.BUFFER_API_KEY;
 const state=!found.url&&!found.stored?"needs_public_url":connected?"queued":"connect_channel";
 for(const channel of wanted)
  await db.prepare("INSERT INTO channel_queue(import_id,channel,state,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(import_id,channel) DO UPDATE SET state=excluded.state,error=NULL,updated_at=excluded.updated_at")
   .bind(importId,channel,state,now,now).run();
 await db.prepare("UPDATE video_imports SET state='queued',updated_at=? WHERE id=?").bind(now,importId).run();
 return {import_id:importId,channels:wanted,state,
  hint:state==="connect_channel"?"Collega Buffer e i canali YouTube/TikTok/Instagram: la coda parte da sola appena il canale è collegato."
   :state==="needs_public_url"?"Serve l'URL pubblico del video (per esempio public/videos/ nel repository) perché Buffer lo possa prendere."
   :"In coda: l'invio automatico usa il percorso Buffer già presente nello studio, dopo l'approvazione di Master."};
}

export function validateEngineParams(x){
 const p={};
 for(const spec of ENGINE25D.parameters){
  let v=x?.[spec.id]??spec.default;
  if(spec.type==="number"){v=Number(v);if(!Number.isFinite(v)||v<spec.min||v>spec.max)throw Error("Invalid "+spec.id)}
  else if(spec.type==="choice"){v=word(v,30);if(!spec.options.includes(v))throw Error("Invalid "+spec.id)}
  else if(spec.type==="lines"){v=(Array.isArray(v)?v:String(v).split("\n")).map(s=>word(s,90)).filter(Boolean).slice(0,12);if(!v.length)throw Error("Invalid lines")}
  else v=word(v,120)||spec.default;
  p[spec.id]=v;
 }
 return p;
}

export async function queueEngineJob(db,x,now=Date.now()){
 const params=validateEngineParams(x);await ensureControlSchema(db);
 const row=await db.prepare("INSERT INTO engine25d_jobs(params,created_at,updated_at) VALUES(?,?,?) RETURNING id")
  .bind(JSON.stringify(params),now,now).first();
 return {id:row.id,params,state:"queued",
  command:"python studio/autonomous_25d.py --params engine25d-job-"+row.id+".json --out aion-25d-"+row.id+".mp4",
  hint:"Il Worker non può eseguire Python: il job resta in coda per il runner locale, che lo rende senza chiavi e poi importa il file."};
}


// --- Upload diretto dal browser ---------------------------------------------------------------------------------
// Il file arriva a pezzi da 5 MiB (la stessa forma dei film dello studio in KV): se la connessione cade,
// si riprende dai pezzi mancanti, senza ricominciare. Massimo 100 MiB, dentro il budget KV esistente.
const hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");
export async function openImportUpload(env,x,now=Date.now()){
 const v=validateImport({...x,url:x?.url||null,filename:x?.filename||"video.mp4"});
 if(!Number.isSafeInteger(v.bytes)||v.bytes<1000||v.bytes>MOST_BYTES)throw Error("Invalid bytes");
 if(!env.VIDEO)throw Error("No video store");
 await ensureControlSchema(env.DB);
 const capacity=await videoCapacity(env,now);
 if(!capacity.available||capacity.filmBytes+capacity.unknownFilms+v.bytes>FILM_BUDGET)throw Error("Video store full");
 const version=hex(crypto.getRandomValues(new Uint8Array(16)));
 const row=await env.DB.prepare("INSERT INTO video_imports(source,title,url,filename,bytes,seconds,note,version,stored,state,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,1,'uploading',?,?) RETURNING id")
  .bind(v.source,v.title,v.url,v.filename,v.bytes,v.seconds,v.note,version,now,now).first();
 return {id:row.id,version,part_bytes:PART_BYTES,parts:Math.ceil(v.bytes/PART_BYTES),got:0,state:"uploading"};
}
export async function resumeImportUpload(env,x){
 await ensureControlSchema(env.DB);
 const row=await env.DB.prepare("SELECT id,version,bytes,got,state,filename FROM video_imports WHERE id=?").bind(Number(x?.id)).first();
 if(!row||row.state!=="uploading"||!row.version)throw Error("Import not found");
 return {id:row.id,version:row.version,part_bytes:PART_BYTES,parts:Math.ceil(row.bytes/PART_BYTES),got:row.got,state:row.state,filename:row.filename};
}
export async function receiveImportPart({env,request},now=Date.now()){
 if(!authed(env,request))return reply({error:"Unauthorized"},401);
 const q=new URL(request.url).searchParams,id=Number(q.get("id")),part=Number(q.get("part")),version=q.get("version");
 await ensureControlSchema(env.DB);
 const row=await env.DB.prepare("SELECT version,bytes,got,state FROM video_imports WHERE id=?").bind(id).first();
 if(!env.VIDEO||!row||row.version!==version)return reply({error:"Not waiting for this video"},409);
 const parts=Math.ceil(row.bytes/PART_BYTES);
 if(row.state==="imported"||row.state==="queued")return reply({state:row.state,got:row.got,parts});
 if(row.state!=="uploading")return reply({error:"Not waiting for this video"},409);
 const size=part===parts-1?row.bytes-PART_BYTES*(parts-1):PART_BYTES;
 if(!Number.isInteger(part)||part<0||part>=parts||Number(request.headers.get("Content-Length"))!==size)
  return reply({error:"Invalid part"},400);
 const data=await request.arrayBuffer();
 if(data.byteLength!==size)return reply({error:"Invalid part"},400);
 await env.VIDEO.put("video/"+version+"/"+part,data);
 const all=2**parts-1;
 const done=await env.DB.prepare("UPDATE video_imports SET got=got|?,state=CASE WHEN got|?=? THEN 'imported' ELSE 'uploading' END,updated_at=? WHERE id=? AND version=? AND state='uploading' RETURNING state,got")
  .bind(2**part,2**part,all,now,id,version).first();
 return reply({state:done?.state??"imported",got:done?.got??all,parts});
}

export async function controlSnapshot(env,now=Date.now()){
 const db=env.DB;await ensureControlSchema(db);
 const [imports,queue,jobs]=await db.batch([
  db.prepare("SELECT id,source,title,url,filename,bytes,seconds,note,version,got,stored,state,created_at FROM video_imports ORDER BY id DESC LIMIT 30"),
  db.prepare("SELECT q.id,q.import_id,q.channel,q.state,q.error,q.updated_at,i.title FROM channel_queue q JOIN video_imports i ON i.id=q.import_id ORDER BY q.id DESC LIMIT 40"),
  db.prepare("SELECT id,params,state,result,error,created_at FROM engine25d_jobs ORDER BY id DESC LIMIT 15")]);
 return {
  objective:"Fare video direttamente, importarli e pubblicarli. Nient'altro consuma giri automatici.",
  sources:VIDEO_SOURCES,combos:SECONDARY_COMBOS,disabledAI:DISABLED_AI,engine:ENGINE25D,
  channels:CHANNELS_PANEL.map(c=>({...c,connected:!!env.BUFFER_API_KEY,
   state:env.BUFFER_API_KEY?"collegato via Buffer":"da collegare su Buffer"})),
  imports:await Promise.all(imports.results.map(async v=>({...v,parts:v.bytes?Math.ceil(v.bytes/PART_BYTES):0,
   src:v.stored&&v.version&&env.AION_VIEW_TOKEN?await videoLink(env.AION_VIEW_TOKEN,v,(Math.floor(now/21600000)+2)*21600000):v.url}))),
  queue:queue.results,
  engineJobs:jobs.results.map(j=>({...j,params:JSON.parse(j.params)})),
  at:now
 };
}

async function readJson(request){
 const raw=await request.text();if(raw.length>16000)throw Error("Too large");
 return JSON.parse(raw||"{}");
}

export async function controlPanelRequest({env,request},now=Date.now()){
 if(!authed(env,request))return reply({error:"Unauthorized"},401);
 const path=new URL(request.url).pathname;
 try{
  if(request.method==="GET"&&(path===CONTROL_PATH||path===IMPORT_PATH||path===ENGINE25D_PATH))
   return reply(await controlSnapshot(env,now));
  if(path===IMPORT_PART_PATH&&request.method==="PUT")return receiveImportPart({env,request},now);
  if(request.method!=="POST")return reply({error:"Method not allowed"},405);
  const x=await readJson(request);
  if(path===IMPORT_PATH&&x?.action==="publish")return reply(await enqueuePublish(env.DB,x,env,now));
  if(path===IMPORT_PATH&&x?.action==="open")return reply(await openImportUpload(env,x,now));
  if(path===IMPORT_PATH&&x?.action==="resume")return reply(await resumeImportUpload(env,x));
  if(path===IMPORT_PATH)return reply(await registerImport(env.DB,x,now));
  if(path===ENGINE25D_PATH)return reply(await queueEngineJob(env.DB,x,now));
  return reply({error:"Not found"},404);
 }catch(e){
  const known=/^Invalid|^Missing|^Import not found|^Too large|^Video store full|^No video store/.test(e.message);
  return reply({error:known?e.message:"Control panel unavailable"},known?400:503);
 }
}
