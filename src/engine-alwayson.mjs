// Motore always-on gratuito: il Worker Cloudflare (cron già esistente, ogni 5 minuti)
// fa da guardiano della coda e da carburante per le 8 fasi di produzione.
// - Job LEGGERI (presentazione breve): render cloud immediato nel Worker, un SVG
//   animato procedurale vero (deterministico da seme/parametri), caricato in Libreria.
//   Non è l'MP4 premium: è etichettato "cloud-leggero" e si può riprovare col runner.
// - Job PESANTI (arena/gara/cartone, lunghi, premium): restano per il runner locale;
//   il watchdog li sorveglia (lease scaduti, retry) e dice onestamente "aspetta runner".
// - Le API gratuite ALIMENTANO le fasi (fuel-router): schede/plate/keyframe, voci,
//   motion, QA. Generazione esterna = solo combo manuale (regola di progetto);
//   automatico è solo il nostro motore procedurale + watchdog. Quota finita = si
//   aspetta o si usa il fallback procedurale, mai un completamento finto.
// Zero spesa: nessun servizio a pagamento, nessuna chiave nuova. Workers AI resta
// spenta finché la quota gratuita non è verificabile (piano paid, vedi control-panel).

export const ALWAYS_ON_TICK_CRON="3-59/5 * * * *"; // stesso cron executor esistente: nessun cron nuovo (free max 5)
export const CLOUD_LIGHT_DAILY_CAP_DEFAULT=20;      // tetto duro nostro: KV/D1 restano lontani dai limiti free
export const RUNNER_FRESH_MS=30000;
export const JOB_LEASE_MS=120000;
export const JOB_MAX_ATTEMPTS=3;

const esc=s=>String(s??"").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);

// --- Classificazione light vs heavy -------------------------------------------------
export function classifyEngineJob(params={}){
 const reasons=[];
 const mode=params.mode||"presentazione",duration=Number(params.duration)||12;
 if(mode!=="presentazione")reasons.push("modalità "+mode+" (arena/gara/cartone = render premium locale)");
 if(duration>15)reasons.push("durata "+duration+" s oltre il tetto cloud di 15 s");
 if(params.render_quality==="premium")reasons.push("qualità render premium");
 if(params.quality==="alta")reasons.push("export qualità alta");
 if(Number(params.sparks)>160)reasons.push("troppe scintille/particelle per il render cloud");
 if(params.cinematography==="si"&&mode!=="presentazione")reasons.push("regia cinematografica multi-shot");
 const light=reasons.length===0;
 return {class:light?"leggero":"pesante",light,
  route:light?"cloud-always-on":"runner-locale",
  reasons:light?["presentazione breve: il Worker la rende da solo, 24/7, senza runner"]:reasons};
}

// --- Fuel-router: le API gratuite alimentano le 8 fasi ------------------------------
// mode: "automatico" = gira da solo a costo zero verificato; "manuale" = combo di
// Mirko (generazione esterna mai automatica); "bloccato" = richiede pagamento/carta;
// "escluso" = vietato da regola di progetto. fallback = modulo procedurale nostro.
export const FUEL_SOURCES=[
 {id:"cloudflare-cron",name:"Cloudflare Workers Cron + D1/KV",mode:"automatico",cost:"0 (piano esistente)",
  quota:"Cron ogni 5 min (5 trigger max free); D1 free 5M righe lette/100k scritte al giorno; KV free 100k letture/1k scritture al giorno, 1 GB",
  feeds:["animatic","compositing_vfx","esportazione"],does:"Watchdog coda, render leggero SVG, stato live, cache asset e contatori quota."},
 {id:"procedural",name:"Motore procedurale AION (Python locale + JS cloud)",mode:"automatico",cost:"0",
  quota:"Nessuna quota: è codice nostro",feeds:["scrittura_storyboard","musiche_dialoghi","animatic","layout_timing","animazione","background","compositing_vfx","esportazione"],
  does:"Fallback sempre disponibile di ogni fase: battute, musica, pupazzi, fondali, compositing, QA contact-sheet."},
 {id:"workers-ai",name:"Cloudflare Workers AI",mode:"manuale",cost:"0 entro 10.000 neuroni/giorno; oltre = a pagamento su piano paid",
  quota:"10.000 neuroni/giorno gratis (reset 00:00 UTC); SPENTA finché la telemetria neuroni non rende la zero-spesa verificabile",
  feeds:["scrittura_storyboard","layout_timing","background"],does:"Storyboard da brief, schede personaggio/plate, QA visione: solo combo manuale con tetto giornaliero."},
 {id:"pollinations-classic",name:"Pollinations Free API Classic (immagini)",mode:"manuale",cost:"0 senza account",
  quota:"1 immagine ogni 45 s per IP, modello base, ~768px, watermark; oltre: 402 con Retry-After",
  feeds:["layout_timing","background"],does:"Plate ambiente e keyframe di riferimento da ridisegnare/cache; mai in automatico, mai come frame finale col watermark."},
 {id:"ai-horde",name:"AI Horde (volontari)",mode:"manuale",cost:"0, senza chiave (anonimo = ultima priorità)",
  quota:"Nessuna quota fissa: coda volontaria, attese di minuti e timeout possibili; kudos non acquistabili",
  feeds:["layout_timing","background","animazione"],does:"Disegno sostitutivo/plate in combo manuale; i prompt li vedono i volontari: niente dati privati."},
 {id:"hf-zerogpu",name:"Hugging Face ZeroGPU Spaces",mode:"manuale",cost:"0 entro quota; Inference Providers free = nessun credito",
  quota:"5 min GPU/giorno account free (2 senza login), max 2 Space ZeroGPU propri; Inference Providers: crediti solo a pagamento/PRO",
  feeds:["animazione","layout_timing"],does:"Clip/motion di finalizzazione su scena approvata, una alla volta a mano; non è un render 24/7."},
 {id:"modal",name:"Modal (CPU/GPU serverless)",mode:"bloccato",cost:"30 $/mese di credito Starter, MA carta obbligatoria e oltre-credito addebitato",
  quota:"Non usato: aggiungere un metodo di pagamento viola la zero-spesa di Mirko",
  feeds:["animazione","compositing_vfx"],does:"Solo se un giorno Mirko decide lui di collegarlo con budget duro; oggi escluso."},
 {id:"github-actions",name:"GitHub Actions",mode:"escluso",cost:"0 su repo pubblico (runner standard illimitati)",
  quota:"Vietato per i video da regola di progetto: Actions solo pubblicazione/CI, mai render",
  feeds:[],does:"Non alimenta il motore: resta CI/test e pubblicazione."},
 {id:"runner-locale",name:"Runner locale (PC di Mirko / questa VM)",mode:"automatico",cost:"0 (elettricità a parte)",
  quota:"Nessuna quota API; dipende dal computer acceso",feeds:["animazione","compositing_vfx","esportazione"],
  does:"Render premium MP4 arena/gara/cartone con ffmpeg; il watchdog cloud lo sorveglia e recupera i lease scaduti."}
];
export const PRODUCTION_PHASES=[
 {id:"scrittura_storyboard",n:1,name:"Scrittura e storyboard",fuel:["workers-ai","procedural"],cache:"brief+template"},
 {id:"musiche_dialoghi",n:2,name:"Musiche e dialoghi",fuel:["procedural"],cache:"testo battute+voce+tempo"},
 {id:"animatic",n:3,name:"Animatic / story reel",fuel:["cloudflare-cron","procedural"],cache:"params job"},
 {id:"layout_timing",n:4,name:"Layout e timing (model sheet, plate)",fuel:["workers-ai","pollinations-classic","ai-horde","procedural"],cache:"personaggio+vista+stile"},
 {id:"animazione",n:5,name:"Animazione (keyframe, motion, clip)",fuel:["runner-locale","hf-zerogpu","procedural"],cache:"scena+beat+camera"},
 {id:"background",n:6,name:"Background (fondali)",fuel:["pollinations-classic","ai-horde","workers-ai","procedural"],cache:"ambiente+luce+tema"},
 {id:"compositing_vfx",n:7,name:"Compositing e VFX",fuel:["runner-locale","cloudflare-cron","procedural"],cache:"livelli+grading"},
 {id:"esportazione",n:8,name:"Esportazione",fuel:["runner-locale","cloudflare-cron"],cache:"formato+qualità"}
];
// Chiave di cache deterministica: stesso input = stesso asset, quota non sprecata.
export function fuelCacheKey(phase,inputs={}){
 const raw=phase+"|"+Object.keys(inputs).sort().map(k=>k+"="+word(inputs[k],120)).join("|");
 let h=5381;for(let i=0;i<raw.length;i++)h=((h<<5)+h+raw.charCodeAt(i))>>>0;
 return "fuel/"+phase+"/"+h.toString(36);
}
export function fuelPlan(params={},env={}){
 const cls=classifyEngineJob(params);
 return PRODUCTION_PHASES.map(ph=>{
  const options=ph.fuel.map(id=>FUEL_SOURCES.find(s=>s.id===id)).filter(Boolean);
  const auto=options.find(s=>s.mode==="automatico"&&(cls.light||s.id!=="cloudflare-cron"||ph.id==="animatic"));
  const chosen=auto||options[options.length-1];
  return {phase:ph.id,n:ph.n,name:ph.name,source:chosen.id,sourceName:chosen.name,mode:chosen.mode,
   cacheKey:fuelCacheKey(ph.id,{title:params.title,mode:params.mode,theme:params.theme,seed:params.seed,mood:params.mood}),
   alternatives:options.filter(s=>s.id!==chosen.id).map(s=>({id:s.id,mode:s.mode,quota:s.quota})),
   note:chosen.mode==="automatico"?"Parte da solo a costo zero.":"Serve la combo manuale di Mirko; senza, usa il fallback procedurale."};
 });
}

// --- Render leggero cloud: SVG animato procedurale ----------------------------------
const MOODS={giorno:["#8fd8ff","#e8fbff","#ffd94d","#5fbf77"],tramonto:["#ff9a5c","#ffe3b3","#ff6b4a","#7a5c8f"],
 notte:["#16264d","#3b4a7a","#f4f1d6","#2c4a3e"],festa:["#c39bff","#ffe6f7","#ff5ca8","#4ac8a8"]};
export function renderLightSvg(params={}){
 const mood=MOODS[params.mood]||MOODS.giorno,duration=Math.min(15,Math.max(3,Number(params.duration)||12));
 const seed=Math.abs(Math.floor(Number(params.seed)||7)),title=esc(word(params.title,60)||"AION presenta");
 const lines=(Array.isArray(params.lines)?params.lines:["Ciao! Sono AION."]).map(l=>word(l,60)).filter(Boolean).slice(0,6);
 const sparks=Math.min(60,Math.max(0,Number(params.sparks)||40));
 let rnd=seed*2654435761>>>0;const next=()=>{rnd=(rnd*1664525+1013904223)>>>0;return rnd/4294967296};
 const stars=Array.from({length:sparks},()=>{
  const x=Math.round(next()*540),y=Math.round(next()*700),r=(1+next()*2.5).toFixed(1),d=(next()*duration).toFixed(2);
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="#fff" opacity=".7"><animate attributeName="opacity" values=".15;.9;.15" dur="2.4s" begin="${d}s" repeatCount="indefinite"/></circle>`}).join("");
 const per=duration/Math.max(1,lines.length);
 const bubbles=lines.map((l,i)=>{
  const begin=(i*per).toFixed(2),end=((i+1)*per).toFixed(2);
  return `<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.08;0.92;1" dur="${per.toFixed(2)}s" begin="${begin}s" fill="freeze"/>`
   +`<rect x="60" y="150" width="420" height="92" rx="26" fill="#ffffff" opacity=".94"/>`
   +`<polygon points="250,242 285,242 262,282" fill="#ffffff" opacity=".94"/>`
   +`<text x="270" y="205" text-anchor="middle" font-family="Verdana,sans-serif" font-size="27" font-weight="bold" fill="#223">${esc(l)}</text></g>`}).join("");
 return `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 960" width="540" height="960" role="img" aria-label="${title}">`
 +`<title>${title} — versione cloud leggera AION (SVG animato, ${duration} s)</title>`
 +`<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${mood[0]}"/><stop offset="1" stop-color="${mood[1]}"/></linearGradient></defs>`
 +`<rect width="540" height="960" fill="url(#sky)"/>${stars}`
 +`<circle cx="450" cy="120" r="52" fill="${mood[2]}"><animate attributeName="r" values="52;57;52" dur="3s" repeatCount="indefinite"/></circle>`
 +`<ellipse cx="90" cy="930" rx="330" ry="190" fill="${mood[3]}"/><ellipse cx="500" cy="960" rx="320" ry="210" fill="${mood[3]}" opacity=".75"/>`
 +`<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -26;0 0" dur="1.2s" repeatCount="indefinite"/>`
 +`<ellipse cx="270" cy="700" rx="105" ry="125" fill="#f7b731"/><circle cx="270" cy="540" r="92" fill="#ffd94d"/>`
 +`<polygon points="205,478 232,392 262,470" fill="#f7b731"/><polygon points="335,478 308,392 278,470" fill="#f7b731"/>`
 +`<circle cx="238" cy="532" r="13" fill="#223"/><circle cx="302" cy="532" r="13" fill="#223"/>`
 +`<path d="M232 582 Q270 616 308 582" stroke="#223" stroke-width="9" fill="none" stroke-linecap="round"/>`
 +`<rect x="252" y="596" width="36" height="30" rx="5" fill="#fff" stroke="#d9a400" stroke-width="3"/>`
 +`<g><animateTransform attributeName="transform" type="rotate" values="-14 368 660;22 368 660;-14 368 660" dur="1.2s" repeatCount="indefinite"/>`
 +`<rect x="352" y="560" width="34" height="118" rx="17" fill="#f7b731"/></g>`
 +`<rect x="154" y="560" width="34" height="118" rx="17" fill="#f7b731" transform="rotate(18 171 660)"/></g>`
 +bubbles
 +`<text x="270" y="900" text-anchor="middle" font-family="Verdana,sans-serif" font-size="34" font-weight="bold" fill="#223">${title}</text>`
 +`<text x="270" y="938" text-anchor="middle" font-family="Verdana,sans-serif" font-size="17" fill="#445">AION-STUDIO · cloud leggero always-on · seme ${seed}</text></svg>`;
}

// --- Schema/contatori quota ----------------------------------------------------------
export const ALWAYS_ON_SCHEMA=[
 `CREATE TABLE IF NOT EXISTS engine_alwayson(id INTEGER PRIMARY KEY CHECK(id=1),last_tick_at INTEGER,last_action TEXT,state TEXT)`,
 `CREATE TABLE IF NOT EXISTS engine_fuel_usage(day TEXT NOT NULL,source TEXT NOT NULL,used INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(day,source))`
];
export async function ensureAlwaysOnSchema(db){
 for(const s of ALWAYS_ON_SCHEMA)try{await db.prepare(s).run()}catch{}
 // Le tabelle coda esistono già in produzione; in test le crea control-panel. Qui solo colonne nuove.
 for(const alter of ["ALTER TABLE engine25d_jobs ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0",
  "ALTER TABLE engine25d_jobs ADD COLUMN runner TEXT","ALTER TABLE engine25d_jobs ADD COLUMN lease_until INTEGER",
  "ALTER TABLE engine25d_jobs ADD COLUMN heartbeat_at INTEGER","ALTER TABLE engine25d_jobs ADD COLUMN progress TEXT"])
  try{await db.prepare(alter).run()}catch{}
}
export const cloudLightCap=env=>Math.min(200,Math.max(1,Number(env?.AION_CLOUD_LIGHT_DAILY_CAP)||CLOUD_LIGHT_DAILY_CAP_DEFAULT));
export async function fuelUsageToday(db,now=Date.now()){
 await ensureAlwaysOnSchema(db);
 const day=new Date(now).toISOString().slice(0,10);
 const rows=await db.prepare("SELECT source,used FROM engine_fuel_usage WHERE day=?").bind(day).all();
 const used={};for(const r of rows.results||[])used[r.source]=r.used;
 return {day,used};
}
async function bumpFuel(db,source,now){
 const day=new Date(now).toISOString().slice(0,10);
 const row=await db.prepare("INSERT INTO engine_fuel_usage(day,source,used) VALUES(?,?,1) ON CONFLICT(day,source) DO UPDATE SET used=used+1 RETURNING used")
  .bind(day,source).first();
 return row?.used??1;
}

// --- Watchdog + render cloud ---------------------------------------------------------
const hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");
export async function alwaysOnTick(env,now=Date.now()){
 const db=env?.DB;if(!db)return {did:"nothing",why:"no_db"};
 await ensureAlwaysOnSchema(db);
 // 1) Lease scaduti: prima si recuperavano solo al prossimo claim; ora ogni 5 min da soli.
 const failed=await db.prepare("UPDATE engine25d_jobs SET state='failed',lease_until=NULL,error=?,updated_at=? WHERE state='running' AND lease_until IS NOT NULL AND lease_until<? AND attempts>=?")
  .bind("Il runner si è fermato durante il render e i "+JOB_MAX_ATTEMPTS+" tentativi sono finiti. Controlla il computer del runner, poi premi Riprova.",now,now,JOB_MAX_ATTEMPTS).run();
 const requeued=await db.prepare("UPDATE engine25d_jobs SET state='queued',lease_until=NULL,runner=NULL,error=?,updated_at=? WHERE state='running' AND lease_until IS NOT NULL AND lease_until<?")
  .bind("Il runner si è fermato a metà: il job è tornato in coda e riparte da solo.",now,now).run();
 const stamp=async(action,state)=>{
  await db.prepare("INSERT INTO engine_alwayson(id,last_tick_at,last_action,state) VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET last_tick_at=excluded.last_tick_at,last_action=excluded.last_action,state=excluded.state")
   .bind(now,action,state).run();
  return {did:action,state,requeued:requeued.meta?.changes??0,failed:failed.meta?.changes??0,at:now};
 };
 // 2) Runner libero e online: i leggeri li rende lui in MP4 (qualità migliore), non rubarglieli.
 const runner=await db.prepare("SELECT name,state,current_job,updated_at FROM engine_runner WHERE id=1").first().catch(()=>null);
 const runnerOnline=!!runner&&now-runner.updated_at<=RUNNER_FRESH_MS;
 const runnerBusy=runnerOnline&&!!runner.current_job;
 const queued=await db.prepare("SELECT id,params FROM engine25d_jobs WHERE state='queued' ORDER BY id LIMIT 10").all();
 const jobs=(queued.results||[]).map(j=>{let p={};try{p=JSON.parse(j.params)}catch{}return {id:j.id,params:p,cls:classifyEngineJob(p)}});
 const light=jobs.find(j=>j.cls.light),heavy=jobs.filter(j=>!j.cls.light);
 if(!light)return stamp("watchdog",heavy.length?(runnerOnline?"pesanti-in-coda-runner-online":"in-attesa-runner"):"coda-vuota");
 if(runnerOnline&&!runnerBusy)return stamp("watchdog","runner-libero-prende-lui");
 // 3) Quota cloud del giorno: finita = aspetta domani/runner, mai finto completamento.
 const {used}=await fuelUsageToday(db,now),cap=cloudLightCap(env);
 if((used["cloudflare-cron"]||0)>=cap)return stamp("waiting-quota","quota-cloud-giornaliera-finita");
 if(!env.VIDEO)return stamp("watchdog","senza-store-video");
 // 4) Claim atomico del leggero (stessa guardia del runner: chi arriva primo vince).
 const claimed=await db.prepare("UPDATE engine25d_jobs SET state='running',attempts=attempts+1,runner='cloud-always-on',lease_until=?,heartbeat_at=?,error=NULL,updated_at=? WHERE id=? AND state='queued' RETURNING id,attempts")
  .bind(now+JOB_LEASE_MS,now,now,light.id).first();
 if(!claimed)return stamp("watchdog","job-preso-da-altri");
 try{
  const svg=renderLightSvg(light.params),bytes=new TextEncoder().encode(svg);
  const version=hex(crypto.getRandomValues(new Uint8Array(16)));
  const filename="aion-cloud-"+light.id+".svg";
  const imp=await db.prepare("INSERT INTO video_imports(source,title,filename,bytes,seconds,note,version,got,stored,state,purpose,created_at,updated_at) VALUES('engine25d',?,?,?,?,?,?,1,1,'imported','archive',?,?) RETURNING id")
   .bind(word(light.params.title,140)||"Video motore "+light.id,filename,bytes.byteLength,
    Math.min(15,Math.max(3,Number(light.params.duration)||12)),
    "Versione cloud leggera always-on (SVG animato procedurale, job "+light.id+"): non è l'MP4 premium. Per l'MP4 premi Riprova col runner acceso.",
    version,now,now).first();
  await env.VIDEO.put("video/"+version+"/0",bytes);
  const result={import_id:imp.id,kind:"cloud-svg",title:word(light.params.title,140),filename,bytes:bytes.byteLength,
   seconds:Math.min(15,Math.max(3,Number(light.params.duration)||12)),finished_at:now,
   fuel:fuelPlan(light.params,env).map(f=>({phase:f.phase,source:f.source,mode:f.mode}))};
  await db.prepare("UPDATE engine25d_jobs SET state='done',result=?,error=NULL,lease_until=NULL,heartbeat_at=?,updated_at=? WHERE id=? AND state='running' AND runner='cloud-always-on'")
   .bind(JSON.stringify(result),now,now,light.id).run();
  await bumpFuel(db,"cloudflare-cron",now);
  const out=await stamp("cloud-render","leggero-completato-cloud");
  return {...out,job:light.id,import_id:imp.id,bytes:bytes.byteLength};
 }catch(e){
  await db.prepare("UPDATE engine25d_jobs SET state='queued',runner=NULL,lease_until=NULL,error=?,updated_at=? WHERE id=?")
   .bind("Render cloud leggero non riuscito ("+word(e?.message,160)+"): il job aspetta il runner o il prossimo giro.",now,light.id).run();
  return stamp("cloud-render-failed","leggero-tornato-in-coda");
 }
}

// --- Stato always-on per monitor/dashboard -------------------------------------------
export async function alwaysOnState(env,now=Date.now()){
 const db=env?.DB;
 const base={active:true,tickCron:ALWAYS_ON_TICK_CRON,tickEveryMinutes:5,cloudLightCap:cloudLightCap(env),
  fuel:FUEL_SOURCES,phases:PRODUCTION_PHASES};
 if(!db)return {...base,mode:"sconosciuto",hint:"Database non raggiungibile: stato always-on non verificabile."};
 await ensureAlwaysOnSchema(db);
 const [tick,runner,queued,usage]=await Promise.all([
  db.prepare("SELECT last_tick_at,last_action,state FROM engine_alwayson WHERE id=1").first().catch(()=>null),
  db.prepare("SELECT name,state,current_job,updated_at FROM engine_runner WHERE id=1").first().catch(()=>null),
  db.prepare("SELECT id,params,state FROM engine25d_jobs WHERE state IN ('queued','running') ORDER BY id LIMIT 20").all().catch(()=>({results:[]})),
  fuelUsageToday(db,now)]);
 const runnerOnline=!!runner&&now-runner.updated_at<=RUNNER_FRESH_MS;
 const jobs=(queued.results||[]).map(j=>{let p={};try{p=JSON.parse(j.params)}catch{}
  return {id:j.id,title:p.title||"Video del motore",state:j.state,...classifyEngineJob(p)}});
 const lightQueued=jobs.filter(j=>j.state==="queued"&&j.light).length;
 const heavyQueued=jobs.filter(j=>j.state==="queued"&&!j.light).length;
 const cloudUsed=usage.used["cloudflare-cron"]||0,quotaLeft=Math.max(0,base.cloudLightCap-cloudUsed);
 const warnings=[];
 if(heavyQueued&&!runnerOnline)warnings.push(heavyQueued+" job pesanti aspettano il runner locale: il cloud non li rende (qualità premium), li sorveglia soltanto.");
 if(lightQueued&&quotaLeft===0)warnings.push("Quota render cloud di oggi finita ("+base.cloudLightCap+"/giorno): i leggeri aspettano domani o il runner.");
 if(!tick)warnings.push("Watchdog mai girato: parte al prossimo cron (ogni 5 minuti) dopo il deploy.");
 const mode=lightQueued&&quotaLeft===0?"in-attesa-quota"
  :heavyQueued&&!runnerOnline?"in-attesa-runner"
  :jobs.some(j=>j.state==="running")?"al-lavoro":"attivo";
 const fuelLevels=FUEL_SOURCES.map(s=>({id:s.id,name:s.name,mode:s.mode,cost:s.cost,quota:s.quota,feeds:s.feeds,
  usedToday:usage.used[s.id]||0,
  cap:s.id==="cloudflare-cron"?base.cloudLightCap:null,
  level:s.mode==="automatico"?"disponibile":s.mode==="manuale"?"solo combo manuale":s.mode}));
 return {...base,mode,runnerOnline,runnerBusy:runnerOnline&&!!runner.current_job,
  lastTickAt:tick?.last_tick_at??null,lastAction:tick?.last_action??null,lastState:tick?.state??null,
  tickAgeS:tick?.last_tick_at?Math.round((now-tick.last_tick_at)/1000):null,
  queuedLight:lightQueued,queuedHeavy:heavyQueued,jobs,cloudUsedToday:cloudUsed,cloudQuotaLeft:quotaLeft,
  fuelLevels,warnings,
  hint:mode==="al-lavoro"?"Always-on attivo: un job è in lavorazione (cloud o runner)."
   :mode==="in-attesa-quota"?"Always-on attivo ma quota cloud di oggi finita: i job leggeri aspettano domani o il runner, niente finte."
   :mode==="in-attesa-runner"?"Always-on attivo: i job pesanti aspettano il runner locale acceso; i leggeri li farebbe il cloud da solo."
   :"Always-on attivo: controllo coda ogni 5 minuti, job leggeri resi dal cloud anche a runner spento."};
}

// --- Planner serie / calendario --------------------------------------------------------
export function planSeries({episodes=6,start="2027-01-04",heavyPerDay=1,lightPerDay=4,series="AION CARTOONS"}={}){
 const templates=[["arena","Scontro in arena"],["gara","Gran premio"],["caccia","Caccia al tesoro"],
  ["inseguimento","Inseguimento"],["salvataggio","Salvataggio"],["contest","Contest finale"]];
 const hooks=["Un'ombra entra nell'arena…","Il trofeo sparisce dal podio…","Una mappa misteriosa cade dal cielo…",
  "Qualcuno ha manomesso i freni…","Un grido arriva dalla torre…","Il campione misterioso si toglie la maschera…"];
 const out=[];let day=new Date(start+"T12:00:00Z"),heavyToday=0,lightToday=0;
 const advance=()=>{day=new Date(day.getTime()+86400000);heavyToday=0;lightToday=0};
 for(let i=0;i<Math.min(52,Math.max(1,episodes));i++){
  const [template,name]=templates[i%templates.length],heavy=template!=="contest"||i%2===0;
  if(heavy&&heavyToday>=heavyPerDay)advance(); if(!heavy&&lightToday>=lightPerDay)advance();
  if(heavy)heavyToday++;else lightToday++;
  out.push({episode:i+1,series,template,title:name+" · Ep. "+(i+1),date:day.toISOString().slice(0,10),
   class:heavy?"pesante (runner)":"leggero (cloud)",renderBudget:heavy?"1 render premium/giorno":"entro quota cloud "+lightPerDay+"/giorno",
   cliffhanger:hooks[i%hooks.length],payoff:i===0?"Apertura serie: presenta AION e la posta in gioco.":"Risolve: "+hooks[(i-1)%hooks.length],
   poll:"Chi vincerà l'episodio "+(i+2)+"? Vota nei commenti (sondaggio dal pannello, nessuna automazione esterna)."});
 }
 return out;
}

// --- Feedback audience (solo statistiche già in casa, niente YouTube) -------------------
export function audienceCheck({title="",lines=[],duration=12,stats=null}={}){
 const checks=[],first=word(lines[0],90),hookWords=first.split(/\s+/).filter(Boolean).length;
 checks.push({id:"hook-2s",ok:hookWords>0&&hookWords<=7,
  detail:hookWords?`Prima battuta di ${hookWords} parole: nei primi 2 s deve capirsi la posta in gioco.`:"Manca la battuta d'apertura: i primi 2 s decidono se restano."});
 const density=duration>0?lines.length/(duration/10):0;
 checks.push({id:"ritmo",ok:density>=2&&density<=6,detail:`${lines.length} battute in ${duration} s (${density.toFixed(1)} ogni 10 s): sotto 2 è lento, sopra 6 è frenetico.`});
 checks.push({id:"titolo",ok:title.length>=12&&title.length<=60,detail:`Titolo di ${title.length} caratteri: 12–60 è la fascia leggibile su mobile.`});
 const variants=[title,title.replace(/\s+/g," ").trim()+" 😱",
  "Chi vincerà? "+title.replace(/^(chi vincerà\?\s*)/i,""),title.toUpperCase().slice(0,60)]
  .filter((v,i,a)=>v&&a.indexOf(v)===i).slice(0,3)
  .map((v,i)=>({variant:String.fromCharCode(65+i),title:v,thumbnail:"Frame "+(i===0?"fotofinish/KO":i===1?"reazione primo piano":"trofeo e vincitore")+" con titolo grande, max 3 parole"}));
 return {checks,variants,statsUsed:stats?"statistiche canali già raccolte (Buffer)":"nessuna statistica ancora: controlli solo su hook/ritmo/titolo",
  note:"A/B titolo/thumbnail si decide a mano dai numeri in Libreria: nessuna pubblicazione automatica di varianti."};
}

// --- Budget storage/versioni -------------------------------------------------------------
export function storageBudget({filmBytes=0,budgetBytes=0,imports=0,cloudJobsToday=0,cloudCap=CLOUD_LIGHT_DAILY_CAP_DEFAULT}={}){
 const pct=budgetBytes>0?Math.round(1000*filmBytes/budgetBytes)/10:null;
 const warnings=[];
 if(pct!=null&&pct>=80)warnings.push("Archivio video all'"+pct+"% del budget KV: archivia o rimuovi le versioni vecchie prima di nuovi render pesanti.");
 if(cloudJobsToday>=cloudCap)warnings.push("Quota cloud giornaliera esaurita: nuovi leggeri domani o via runner.");
 return {filmBytes,budgetBytes,usedPct:pct,imports,cloudJobsToday,cloudCap,warnings,
  policy:"Una versione cloud leggera (pochi KB) + una premium MP4 per job: niente duplicati automatici, cache fuel per asset riusati."};
}
