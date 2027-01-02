// Pannello di controllo AION: l'obiettivo è fare video direttamente, importarli e pubblicarli.
// Le IA che non fanno video non lavorano più da sole: restano spente finché Master non le riaccende a mano.
// Hugging Face e simili sono percorsi secondari: partono solo con una combo manuale di finalizzazione.
import {PART_BYTES,MOST_BYTES,videoLink} from "./studio-release.mjs";
import {videoCapacity,FILM_BUDGET} from "./studio-kv-budget.mjs";
import {CHANNELS as BUFFER_CHANNELS,channelsOf,uploadVideo,assetState,createPost,postState} from "./buffer.mjs";
import {SOCIAL_PRESETS,validateSocial} from "./social-presets.mjs";
import {youtubeSetup,youtubeConnected,youtubeQueueStep,decodeSession} from "./youtube-direct.mjs";
import {alwaysOnState,classifyEngineJob,fuelPlan} from "./engine-alwayson.mjs";
import {generatePublishMetadata,isTmpName} from "./publish-metadata.mjs";
export {generatePublishMetadata,isTmpName} from "./publish-metadata.mjs";
export {classifyEngineJob,fuelPlan,FUEL_SOURCES,PRODUCTION_PHASES} from "./engine-alwayson.mjs";
import {parseDescription,sanitizePlan,planSummary,DESCRIBE_EXAMPLES} from "./describe-plan.mjs";
export {parseDescription,DESCRIBE_EXAMPLES} from "./describe-plan.mjs";
export {youtubeSetup} from "./youtube-direct.mjs";
export {SOCIAL_PRESETS} from "./social-presets.mjs";
export const CONTROL_PATH="/api/control-panel";
export const IMPORT_PART_PATH="/api/video-imports/part";
export const IMPORT_PATH="/api/video-imports";
export const ENGINE25D_PATH="/api/engine-25d";
export const ENGINE_LIVE_PATH="/api/engine-live";

// Dove si fanno i video, in ordine di preferenza. "direct" = produce il file video, non solo testo o immagini.
export const VIDEO_SOURCES=[
 {id:"muse",name:"Muse (qui, con AION)",kind:"direct",state:"ready",
  how:"Chiedi il video ad AION in chat: lo genera, lo corregge e te lo consegna. Poi importalo qui sotto con la sua scheda.",
  importHint:"Salva il file dal telefono o dal PC, poi registralo nella pagina Importa con titolo e sorgente Muse."},
 {id:"engine25d",name:"Motore 2.5D autonomo",kind:"direct",state:"ready",
  how:"Gira in locale senza chiavi né servizi esterni: studio/autonomous_25d.py disegna, anima e monta da solo.",
  importHint:"Il file prodotto si registra da solo nella coda quando il runner locale lo consegna, oppure importalo a mano dalla pagina Importa."},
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
 {id:"workers-ai-storyboard",name:"Combo Workers AI · brief → storyboard",provider:"workers_ai",automatic:false,manualOnly:true,
  does:"Trasforma un brief in battute/storyboard con Workers AI, solo quando Master preme la combo. Tetto giornaliero nel Worker.",
  needs:"Binding AI attivo e AION_STORYBOARD_AI=true dopo verifica quota gratuita (oggi spenta: piano paid senza telemetria neuroni, zero-spesa non garantita)."},
 {id:"modal-25d-finalize",name:"Combo Modal · scena 2.5D",provider:"modal",automatic:false,manualOnly:true,
  does:"Manda una singola scena 2.5D pesante a Modal invece che al motore autonomo locale.",
  needs:"Credenziali Modal già configurate nel Worker."},
 {id:"openart-manual",name:"OpenArt · MANUALE",provider:"openart",automatic:false,manualOnly:true,
  does:"Studio AI a pagamento (Starter circa 14 $/mese, possibili crediti gratuiti nuovi account) con Characters coerenti e Director multi-shot. AION esporta solo il pacchetto shot (schede/plate/keyframe/prompt 7 regole) e ricompone le clip shot-XX.mp4 che restituisci: nessuna API pubblica, nessuna automazione, spesa del motore 0. Guida: docs/openart-manuale.md.",
  needs:"Il tuo account/piano OpenArt (i token Muse non possono pagarlo): generi tu a mano, una clip alla volta, poi re-importi nel pacchetto."}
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

// Per cosa carichiamo il video: lo scopo decide cosa succede dopo l'upload.
export const VIDEO_PURPOSES=[
 {id:"publish",name:"Pubblicazione sui canali",does:"Finito il caricamento va in coda per i canali scelti qui sotto.",channels:true},
 {id:"review",name:"Revisione e approvazione",does:"Resta in attesa: Master lo guarda e decide, niente coda canali.",channels:false},
 {id:"series",name:"Episodio della serie",does:"Entra nell'archivio episodi dello studio, senza pubblicazione automatica.",channels:false},
 {id:"archive",name:"Archivio dello studio",does:"Si conserva sul sito e si riguarda dal pannello, senza coda canali.",channels:false},
 {id:"engine-test",name:"Test motore 2.5D",does:"Prova del motore: si guarda e si confronta, niente pubblicazione.",channels:false},
 {id:"other",name:"Altro",does:"Solo registrazione nel pannello: decidi tu dopo cosa farne.",channels:false}
];
export const purposeOf=id=>VIDEO_PURPOSES.find(p=>p.id===id)??VIDEO_PURPOSES[0];

export const CHANNELS_PANEL=[
 {id:"youtube",name:"YouTube",handle:"@AION-STUDIO-i7z",url:"https://www.youtube.com/@AION-STUDIO-i7z",uploadUrl:"https://www.youtube.com/upload",manualUpload:true,via:"Diretto (API YouTube), Buffer o upload manuale"},
 {id:"tiktok",name:"TikTok",handle:"@aionstudio2026",url:"https://www.tiktok.com/@aionstudio2026",uploadUrl:"https://www.tiktok.com/upload",manualUpload:true,via:"Buffer o upload manuale"},
 // Handle Instagram non confermato: resta vuoto, non si inventa.
 {id:"instagram",name:"Instagram Reels",handle:"",url:"",uploadUrl:"",manualUpload:true,via:"Buffer o upload manuale"}
];

// Il percorso del sito, in parole semplici: quattro passi, sempre nello stesso ordine.
// La home li mostra grandi; ogni pagina dice a che passo sei e qual è il prossimo.
export const SITE_FLOW=[
 {n:1,id:"engine",page:"engine",name:"Crea video",does:"Fai il video col motore 2.5D, oppure chiedilo ad AION in chat (Muse).",cta:"Crea un video"},
 {n:2,id:"import",page:"import",name:"Importa",does:"Carica il file sul sito e scegli per cosa serve: pubblicazione, revisione, archivio…",cta:"Importa un video"},
 {n:3,id:"publish",page:"publish",name:"Pubblica",does:"Metti in coda YouTube, TikTok e Instagram. Parte solo se il canale è collegato davvero.",cta:"Vai a Pubblica"},
 {n:4,id:"library",page:"library",name:"Libreria e statistiche",does:"Riguarda i tuoi video, controlla la coda e leggi i numeri dei canali.",cta:"Apri la libreria"}
];

// Checklist di partenza: stati veri, mai finti. "done" solo se il collegamento c'è davvero,
// "todo" con il prossimo passo concreto, "info" per ciò che è pronto ma va verificato al primo uso.
export function siteGuide(env={},data={}){
 const yt=youtubeSetup(env),buffer=!!env.BUFFER_API_KEY;
 const imports=data.imports??[],queue=data.queue??[],jobs=data.engineJobs??[];
 const published=queue.filter(q=>q.state==="sent").length;
 const waiting=queue.filter(q=>["queued","connect_channel","needs_public_url","sent_to_buffer","uploading_youtube"].includes(q.state)).length;
 const channels=CHANNELS_PANEL.map(c=>{
  if(c.id==="youtube"&&yt.connected)return {...c,connected:true,via:"Diretto (API YouTube)",state:"Collegato in modo diretto, senza Buffer"};
  if(buffer&&BUFFER_CHANNELS.includes(c.id))return {...c,connected:true,via:"Buffer",state:"Chiave Buffer presente: il canale si verifica al primo invio"};
  return {...c,connected:false,state:c.id==="youtube"?"Da collegare: diretto YouTube (guida sotto) o Buffer":"Da collegare su Buffer"};
 });
 const anyChannel=channels.some(c=>c.connected);
 const checklist=[
  {id:"engine",name:"Motore 2.5D per creare video",state:"done",detail:"Pronto: gira in locale, senza chiavi e senza spesa. I job si accodano dal sito.",next:"Crea il primo video",page:"engine"},
  {id:"youtube-direct",name:"YouTube diretto (senza Buffer)",
   state:yt.connected?"done":"todo",
   detail:yt.connected?"Collegato: i segreti YT_ sono nel Worker e la coda carica da sola su YouTube."
    :"Non ancora collegato. Mancano i segreti "+yt.missing.join(", ")+" nel Worker Cloudflare: finché mancano, YouTube diretto non parte (niente è finto).",
   next:yt.connected?"Pubblica un video":"Segui la guida YouTube diretto qui sotto",page:yt.connected?"publish":"panel"},
  {id:"buffer",name:"Buffer (TikTok, Instagram e YouTube di riserva)",
   state:buffer?"info":"todo",
   detail:buffer?"Chiave Buffer presente nel Worker. I singoli canali si verificano al primo invio: se un canale non è collegato su Buffer, la coda lo dice e si ferma lì."
    :"Nessuna chiave Buffer nel Worker: TikTok e Instagram non possono partire finché non la colleghi.",
   next:buffer?"Controlla la coda":"Collega Buffer o usa YouTube diretto",page:"publish"},
  {id:"channels",name:"Canali pronti a ricevere video",
   state:anyChannel?"info":"todo",
   detail:channels.map(c=>c.name+": "+c.state).join(" · "),
   next:anyChannel?"Scegli i canali in Importa":"Collega almeno un canale",page:anyChannel?"import":"publish"},
  {id:"library",name:"Libreria video",
   state:imports.length?"done":"info",
   detail:imports.length?imports.length+(imports.length===1?" video sul sito":" video sul sito")+", "+published+(published===1?" pubblicazione confermata":" pubblicazioni confermate")+(waiting?", "+waiting+" in attesa in coda":"")+"."
    :"Ancora nessun video sul sito: importa il primo e lo ritrovi qui.",
   next:imports.length?"Apri la libreria":"Importa il primo video",page:imports.length?"library":"import"}
 ];
 // Il prossimo passo consigliato: se non c'è nessun video si parte da Crea/Importa,
 // se c'è un video ma nessun canale si collega il canale, altrimenti si pubblica.
 const nextStep=!imports.length?SITE_FLOW[0]:!anyChannel?SITE_FLOW[2]:waiting?SITE_FLOW[2]:SITE_FLOW[1];
 return {flow:SITE_FLOW,checklist,channels,nextStep:{...nextStep},
  counts:{imports:imports.length,queue:queue.length,waiting,published,engineJobs:jobs.length},
  bufferConfigured:buffer};
}

// Memoria asset AION: libreria continua in stile Livello 2 da cui il motore
// parte (retrieve-first) invece di generare da zero a ogni episodio.
export const ASSET_MEMORY={
 name:"Memoria asset AION",
 style:"Livello 2 medio cel shading",
 total:476, files:110,
 categories:{personaggi:14,pose:84,espressioni:84,parti:84,ambienti:18,
  stratiSfondo:54,variantiAmbiente:36,oggetti:24,effetti:18,luci:8,
  camera:12,gagBeat:16,palette:12,materiali:12},
 does:"Ambienti, sfondi, personaggi, oggetti, effetti, luci, camera e gag sempre nel nostro stile: descrivi e autonomia cercano prima in libreria, poi generano solo cio' che manca e lo aggiungono alla memoria.",
 grow:"python3 studio/scripts/libreria_asset.py grow --batch 24",
 page:"library"
};

export const ENGINE25D={
 name:"Motore 2.5D autonomo AION",
 entry:"studio/autonomous_25d.py",
 needs:"Solo Python con Pillow e numpy, più ffmpeg. Nessuna chiave, nessun servizio esterno, nessuna spesa.",
 does:[
  "Genera la scena da titolo e battute: sfondo a strati con parallasse, AION pupino animato, bolle di testo, particelle e camera che si muove.",
  "Modalità arena (flagship): scontri umani vs mostri nella grande AION ARENA sempre uguale (colosseo, folla, torce, stendardi, emblema), barre salute, anticipazione/affondi/impatto, mossa speciale, KO, posa vincitore, telecronaca e audio battaglia. Umani cavernicolo/guerriero/cavaliere/arciere/mago, mostri gorilla/tigre/bufalo/orco/drago.",
  "Modalità gara: episodio di corsa verticale con 8 piloti cartoneschi (banana, criceto, fragola, gorilla, pinguino, cipolla, papera, AION), presentazione, semaforo, sorpassi veri, ostacoli, fotofinish, podio col trofeo e audio motori/arcade. Temi vulcano, fantasy, neon, caramelle, neve e deserto, vincitore e piloti scelti da te, seme deterministico. Strumenti: replay slow-motion del fotofinish, HUD broadcast (torre classifica, minimappa, tachimetro, telecronaca), luce giorno/tramonto/notte, color grading, meteo, zoom e speed lines, nomi/colori piloti personalizzati, preset social 9:16/1:1/16:9, thumbnail, contact sheet e metadata per la pubblicazione, torneo a punti e batch di episodi, audio con tempo e modalità musica/motori/muto.",
  "Monta il video verticale con musica procedurale e lo consegna come mp4 pronto da importare.",
  "Look 3D cartoon di default: volume, luce coerente, prospettiva, parallasse, ombre dinamiche, rim e profondità di campo (pseudo-3D ovunque; con Blender locale, 3D vero Cycles CPU). Stile classico 2.5D selezionabile.",
  "Accetta parametri: durata, formato, umore, battute, seme, velocità camera, nebbia e scintille.",
  "Dialoghi doppiati locali (studio/dialogue_tts_25d.py): copione IT/EN per personaggio con voce/pitch/velocità, scratch track prima dell'animazione, lip-sync da inviluppo vocale + visemi, bolle/sottotitoli IT-EN e captions accessibili. Voci gratuite offline: Piper/Kokoro/eSpeak se installati in locale, flite ffmpeg per l'inglese, blip onesti come fallback."
 ],
 describe:{examples:DESCRIBE_EXAMPLES,
  hint:"Descrivi il video in italiano con parole tue: AION capisce tipo, personaggi, ambientazione, vincitore, durata e formato, ti mostra il piano e con un tocco lo mette in coda."},
 parameters:[
  {id:"title",label:"Titolo",type:"text",default:"AION presenta"},
  {id:"lines",label:"Battute (una per riga)",type:"lines",default:["Ciao! Sono AION.","Oggi facciamo un video.","Pronti? Via!"]},
  {id:"duration",label:"Durata (secondi)",type:"number",min:3,max:60,default:12},
  {id:"mood",label:"Umore",type:"choice",options:["giorno","tramonto","notte","festa"],default:"giorno"},
  {id:"seed",label:"Seme",type:"number",min:0,max:999999,default:7},
  {id:"camera",label:"Camera",type:"choice",options:["lenta","normale","veloce"],default:"normale"},
  {id:"fog",label:"Nebbia (0-1)",type:"number",min:0,max:1,default:0.15},
  {id:"sparks",label:"Scintille",type:"number",min:0,max:300,default:80},
  {id:"mode",label:"Modalità",type:"choice",options:["presentazione","gara","arena","cartone","film","regia"],default:"presentazione"},
  {id:"story_template",label:"Template storia (cartone)",type:"choice",options:["arena","gara","caccia","inseguimento","salvataggio","contest"],default:"arena"},
  {id:"episode",label:"Numero episodio",type:"number",min:1,max:999,default:1},
  {id:"series",label:"Serie",type:"text",default:"AION CARTOONS"},
  {id:"human",label:"Umano arena",type:"choice",options:["cavernicolo","guerriero","cavaliere","arciere","mago"],default:"cavernicolo"},
  {id:"monster",label:"Mostro arena",type:"choice",options:["gorilla","tigre","bufalo","orco","drago"],default:"gorilla"},
  {id:"theme",label:"Tema gara",type:"choice",options:["vulcano","fantasy","neon","caramelle","neve","deserto"],default:"vulcano"},
  {id:"winner",label:"Vincitore (gara: pilota · arena: umano/mostro)",type:"choice",options:["banana","criceto","fragola","gorilla","pinguino","cipolla","papera","aion","umano","mostro"],default:"criceto"},
  {id:"racers",label:"Piloti gara (separati da virgola)",type:"text",default:"banana,criceto,fragola,gorilla,pinguino,cipolla,papera,aion"},
  {id:"hud",label:"HUD broadcast",type:"choice",options:["off","base","completo"],default:"base"},
  {id:"replay",label:"Replay fotofinish",type:"choice",options:["no","si"],default:"no"},
  {id:"lighting",label:"Luce",type:"choice",options:["giorno","tramonto","notte"],default:"giorno"},
  {id:"grading",label:"Color grading",type:"choice",options:["nessuno","vivace","cinema","vintage","neon"],default:"nessuno"},
  {id:"weather",label:"Meteo/particelle",type:"choice",options:["nessuno","cenere","pioggia","neve","scintille","coriandoli"],default:"nessuno"},
  {id:"shake",label:"Vibrazione camera",type:"choice",options:["off","leggera","forte"],default:"leggera"},
  {id:"format_preset",label:"Formato social",type:"choice",options:["personalizzato","verticale","quadrato","orizzontale"],default:"personalizzato"},
  {id:"quality",label:"Qualità export",type:"choice",options:["bozza","standard","alta"],default:"standard"},
  {id:"render_quality",label:"Qualità render/movimento",type:"choice",options:["bozza","standard","premium"],default:"standard"},
  {id:"sprite_style",label:"Stile personaggi (sprite dipinti)",type:"choice",options:["rubber-hose","geometrico","dipinto","dipinto_premium"],default:"rubber-hose"},
  {id:"audio_mode",label:"Audio",type:"choice",options:["completo","musica","motori","muto"],default:"completo"},
  {id:"music_tempo",label:"Tempo musica",type:"choice",options:["lento","normale","veloce"],default:"normale"},
  {id:"captions",label:"Sottotitoli bruciati",type:"choice",options:["no","si"],default:"no"},
  {id:"subtitle",label:"Testo sottotitolo",type:"text",default:""},
  {id:"thumbnail",label:"Thumbnail PNG",type:"choice",options:["no","si"],default:"no"},
  {id:"metadata",label:"Metadata JSON",type:"choice",options:["no","si"],default:"no"},
  {id:"contact_sheet",label:"Contact sheet",type:"choice",options:["no","si"],default:"no"},
  {id:"cinematography",label:"Regia cinematografica (shot system)",type:"choice",options:["si","no"],default:"si"},
  {id:"depth_of_field",label:"Profondità di campo",type:"choice",options:["si","no"],default:"si"},
  {id:"dialogue_mode",label:"Dialoghi",type:"choice",options:["blip","voci","sottotitoli"],default:"blip"},
  {id:"dialogue_language",label:"Lingua dialoghi",type:"choice",options:["it","en","it-en"],default:"it-en"},
  {id:"tts_backend",label:"Voce locale (TTS)",type:"choice",options:["auto","piper","kokoro","espeak","flite","blip"],default:"auto"},
  {id:"speech_bubbles",label:"Bolle di dialogo",type:"choice",options:["si","no"],default:"si"},
  {id:"visual_style",label:"Stile visivo",type:"choice",options:["aion-rubber-hose","classico-animato-aion","3d-cartoon","3d-cartoon-blender","2.5d-classico"],default:"aion-rubber-hose"}
 ]
};

const headers={"Cache-Control":"no-store"};
const reply=(body,status=200)=>Response.json(body,{status,headers});
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const authed=(env,request)=>!!env.AION_VIEW_TOKEN&&request.headers.get("Authorization")==="Bearer "+env.AION_VIEW_TOKEN;
// Runner locale: token dashboard oppure segreto dedicato ENGINE_RUNNER_TOKEN (mai nel repo).
const runnerAuthed=(env,request)=>{
 const auth=request.headers.get("Authorization");
 return (!!env.AION_VIEW_TOKEN&&auth==="Bearer "+env.AION_VIEW_TOKEN)
  ||(!!env.ENGINE_RUNNER_TOKEN&&auth==="Bearer "+env.ENGINE_RUNNER_TOKEN);
};

export const CONTROL_SCHEMA=[
 `CREATE TABLE IF NOT EXISTS video_imports(id INTEGER PRIMARY KEY AUTOINCREMENT,source TEXT NOT NULL,title TEXT NOT NULL,
  url TEXT,filename TEXT,bytes INTEGER,seconds REAL,note TEXT,version TEXT,got INTEGER NOT NULL DEFAULT 0,
  stored INTEGER NOT NULL DEFAULT 0,state TEXT NOT NULL DEFAULT 'imported',purpose TEXT NOT NULL DEFAULT 'publish',publish_channels TEXT,social TEXT,
  created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS channel_queue(id INTEGER PRIMARY KEY AUTOINCREMENT,import_id INTEGER NOT NULL,
  channel TEXT NOT NULL,state TEXT NOT NULL DEFAULT 'queued',error TEXT,asset TEXT,post_id TEXT,post_url TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
  UNIQUE(import_id,channel))`,
 `CREATE TABLE IF NOT EXISTS engine25d_jobs(id INTEGER PRIMARY KEY AUTOINCREMENT,params TEXT NOT NULL,
  state TEXT NOT NULL DEFAULT 'queued',result TEXT,error TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS engine_live(id INTEGER PRIMARY KEY CHECK(id=1),state TEXT NOT NULL,updated_at INTEGER NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS engine_runner(id INTEGER PRIMARY KEY CHECK(id=1),name TEXT,state TEXT NOT NULL DEFAULT 'idle',
  current_job INTEGER,updated_at INTEGER NOT NULL)`,
 `CREATE TABLE IF NOT EXISTS ai_storyboard_usage(day TEXT PRIMARY KEY,used INTEGER NOT NULL DEFAULT 0)`
];
export async function ensureControlSchema(db){
 await db.batch(CONTROL_SCHEMA.map(s=>db.prepare(s)));
 // Colonne aggiunte dopo la prima versione: su D1 già in produzione l'ALTER le crea, se ci sono già fallisce e va bene.
 for(const alter of ["ALTER TABLE video_imports ADD COLUMN purpose TEXT NOT NULL DEFAULT 'publish'",
  "ALTER TABLE video_imports ADD COLUMN publish_channels TEXT",
  "ALTER TABLE video_imports ADD COLUMN social TEXT",
  "ALTER TABLE channel_queue ADD COLUMN asset TEXT",
  "ALTER TABLE channel_queue ADD COLUMN post_id TEXT",
  "ALTER TABLE channel_queue ADD COLUMN post_url TEXT",
  "ALTER TABLE engine25d_jobs ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0",
  "ALTER TABLE engine25d_jobs ADD COLUMN runner TEXT",
  "ALTER TABLE engine25d_jobs ADD COLUMN lease_until INTEGER",
  "ALTER TABLE engine25d_jobs ADD COLUMN heartbeat_at INTEGER",
  "ALTER TABLE engine25d_jobs ADD COLUMN progress TEXT"])
  try{await db.prepare(alter).run()}catch{}
}

export function validateImport(x){
 const source=word(x?.source,30),title=word(x?.title,140);
 if(!VIDEO_SOURCES.some(s=>s.id===source))throw Error("Invalid source");
 const purpose=word(x?.purpose,30)||"publish";
 if(!VIDEO_PURPOSES.some(p=>p.id===purpose))throw Error("Invalid purpose");
 const channels=purpose==="publish"&&Array.isArray(x?.channels)
  ?[...new Set(x.channels.map(c=>word(c,30)))].filter(c=>CHANNELS_PANEL.some(k=>k.id===c)):[];
 if(!title)throw Error("Invalid title");
 let url=null;
 if(x?.url){try{const u=new URL(String(x.url));if(u.protocol!=="https:")throw Error();url=u.href.slice(0,600)}catch{throw Error("Invalid url")}}
 const filename=x?.filename?word(x.filename,180):null;
 if(!url&&!filename)throw Error("Missing video");
 const bytes=x?.bytes==null?null:Number(x.bytes),seconds=x?.seconds==null?null:Number(x.seconds);
 if(bytes!=null&&(!Number.isSafeInteger(bytes)||bytes<1||bytes>500*1048576))throw Error("Invalid bytes");
 if(seconds!=null&&(!(seconds>0&&seconds<=3600)))throw Error("Invalid seconds");
 const social=validateSocial(x?.social,{title,purpose,channels});
 return {source,title,url,filename,bytes,seconds,note:word(x?.note,400)||null,purpose,channels,social};
}

export async function registerImport(db,x,now=Date.now()){
 const v=validateImport(x);await ensureControlSchema(db);
 const state=v.purpose==="review"?"awaiting_review":"imported";
 const row=await db.prepare("INSERT INTO video_imports(source,title,url,filename,bytes,seconds,note,purpose,publish_channels,social,state,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) RETURNING id")
  .bind(v.source,v.title,v.url,v.filename,v.bytes,v.seconds,v.note,v.purpose,JSON.stringify(v.channels),JSON.stringify(v.social),state,now,now).first();
 const out={id:row.id,...v,state};
 if(v.purpose==="publish"&&v.channels.length)out.queue=await enqueuePublish(db,{import_id:row.id,channels:v.channels},x?.env??{},now);
 return out;
}

// Accoda la pubblicazione. Senza canale collegato la coda lo dice chiaro: non finge mai un invio riuscito.
export async function enqueuePublish(db,x,env={},now=Date.now()){
 const importId=Number(x?.import_id),channels=Array.isArray(x?.channels)?x.channels:[];
 if(!Number.isInteger(importId)||importId<1)throw Error("Invalid import");
 const wanted=[...new Set(channels.map(c=>word(c,30)))].filter(c=>CHANNELS_PANEL.some(k=>k.id===c));
 if(!wanted.length)throw Error("Invalid channels");
 await ensureControlSchema(db);
 const found=await db.prepare("SELECT id,url,filename,stored,purpose FROM video_imports WHERE id=?").bind(importId).first();
 if(!found)throw Error("Import not found");
 if(found.purpose&&found.purpose!=="publish")
  throw Error("Invalid purpose for publishing: questo video è caricato per "+purposeOf(found.purpose).name.toLowerCase()+", non per la pubblicazione");
 // Percorso per canale: YouTube va diretto (API YouTube) se collegato, altrimenti Buffer se configurato.
 const direct=youtubeConnected(env),buffer=!!env.BUFFER_API_KEY;
 const routeOf=channel=>channel==="youtube"&&direct?"youtube-diretto":buffer&&BUFFER_CHANNELS.includes(channel)?"buffer":null;
 const states={};
 for(const channel of wanted){
  const route=routeOf(channel);
  states[channel]=!found.url&&!found.stored?"needs_public_url":route?"queued":"connect_channel";
  await db.prepare("INSERT INTO channel_queue(import_id,channel,state,created_at,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(import_id,channel) DO UPDATE SET state=excluded.state,error=NULL,updated_at=excluded.updated_at")
   .bind(importId,channel,states[channel],now,now).run();
 }
 const state=Object.values(states).includes("queued")?"queued":Object.values(states)[0];
 await db.prepare("UPDATE video_imports SET state='queued',updated_at=? WHERE id=?").bind(now,importId).run();
 return {import_id:importId,channels:wanted,state,states,
  hint:state==="connect_channel"?"Collega YouTube diretto (guida nel pannello, segreti YT_ nel Worker) oppure Buffer: la coda parte da sola appena un percorso è collegato."
   :state==="needs_public_url"?"Serve il file caricato sul sito o il suo URL pubblico, così la coda lo può prendere e pubblicare."
   :wanted.includes("youtube")&&direct?"In coda: YouTube carica in modo diretto dal sito, senza Buffer, dopo l'approvazione di Master."
   :"In coda: l'invio automatico usa il percorso Buffer già presente nello studio, dopo l'approvazione di Master."};
}

export function validateEngineParams(x){
 const p={};
 // Metadati "descrivi il video": descrizione originale + piano capito viaggiano
 // col job (coda, monitor live, Libreria). Sanitizzati e limitati in dimensione.
 if(x?.description||x?.brief)p.description=word(x.description||x.brief,600);
 const plan=sanitizePlan(x?.plan);if(plan)p.plan=plan;
 for(const spec of ENGINE25D.parameters){
  let v=x?.[spec.id]??spec.default;
  if(spec.type==="number"){v=Number(v);if(!Number.isFinite(v)||v<spec.min||v>spec.max)throw Error("Invalid "+spec.id)}
  else if(spec.type==="choice"){v=word(v,30);if(!spec.options.includes(v))throw Error("Invalid "+spec.id)}
  else if(spec.type==="lines"){v=(Array.isArray(v)?v:String(v).split("\n")).map(s=>word(s,90)).filter(Boolean).slice(0,12);if(!v.length)throw Error("Invalid lines")}
  else v=word(v,120)||spec.default;
  p[spec.id]=v;
 }
 // Vincitore coerente col modo: gara=pilota, arena/cartone-arena/film=umano|mostro.
 const racers=["banana","criceto","fragola","gorilla","pinguino","cipolla","papera","aion"];
 if(p.mode==="gara"&&!racers.includes(p.winner))p.winner="criceto";
 if((p.mode==="arena"||p.mode==="film"||(p.mode==="cartone"&&p.story_template==="arena"))
    &&!["umano","mostro"].includes(p.winner))p.winner="umano";
 return p;
}

// Parametri vecchi o incompleti (job accodati da versioni precedenti): ogni campo invalido
// torna al default ENGINE25D invece di far fallire il job. Il runner riceve sempre params completi.
export function normalizeEngineParams(x){
 const out={};
 if(x?.description||x?.brief)out.description=word(x.description||x.brief,600);
 const plan=sanitizePlan(x?.plan);if(plan)out.plan=plan;
 for(const spec of ENGINE25D.parameters){
  try{out[spec.id]=validateEngineParams({[spec.id]:x?.[spec.id]})[spec.id]}
  catch{out[spec.id]=Array.isArray(spec.default)?[...spec.default]:spec.default}
 }
 const racers=["banana","criceto","fragola","gorilla","pinguino","cipolla","papera","aion"];
 if(out.mode==="gara"&&!racers.includes(out.winner))out.winner="criceto";
 if((out.mode==="arena"||out.mode==="film"||(out.mode==="cartone"&&out.story_template==="arena"))
    &&!["umano","mostro"].includes(out.winner))out.winner="umano";
 return out;
}

// "Descrivi il video": anteprima del piano capito (nessun job) e accodamento
// diretto dalla descrizione. Parser procedurale sempre attivo, zero spesa;
// l'IA gratuita resta una combo manuale opzionale (describeWithOptionalAi).
export function describePreview(x={}){
 const description=word(x?.description||x?.brief,600);
 const plan=parseDescription(description,x?.overrides??{});
 return {plan,summary:planSummary(plan),question:plan.question,
  hint:plan.question?"Ho preparato un piano sensato: se vuoi, rispondi alla domanda con un tocco, altrimenti conferma e lo metto in coda."
   :"Ecco cosa ho capito: conferma con un tocco e lo metto in coda, oppure cambia durata/formato/vincitore coi chip."};
}
export async function queueDescribedJob(db,x={},now=Date.now()){
 const {plan,summary}=describePreview(x);
 const job=await queueEngineJob(db,{...plan.params,
  description:plan.description,plan},now);
 return {...job,plan,summary,
  hint:"«"+plan.title+"» in coda: "+summary+". Il runner locale lo prende da solo quando è acceso."};
}
export async function queueEngineJob(db,x,now=Date.now()){
 // Una descrizione libera senza parametri espliciti passa dal parser.
 if((x?.description||x?.brief)&&!x?.mode)return queueDescribedJob(db,x,now);
 const params=validateEngineParams(x);await ensureControlSchema(db);
 const row=await db.prepare("INSERT INTO engine25d_jobs(params,created_at,updated_at) VALUES(?,?,?) RETURNING id")
  .bind(JSON.stringify(params),now,now).first();
 const cls=classifyEngineJob(params);
 return {id:row.id,params,state:"queued",classification:cls,fuel:fuelPlan(params),
  command:"AION_ENGINE_TOKEN=… python3 studio/queue_runner.py",
  hint:cls.light
   ?"Job leggero always-on: se il runner locale è spento o occupato, il cloud lo rende da solo entro 5 minuti (versione SVG animata in Libreria); col runner locale libero arriva invece l'MP4 premium."
   :"Job pesante ("+cls.reasons.join("; ")+"): in coda per il runner locale, che lo rende in MP4 premium. Il watchdog cloud lo sorveglia ogni 5 minuti e recupera i blocchi; se il runner è spento, aspetta qui detto chiaro."};
}

// --- Consumatore della coda motore --------------------------------------------------------------------------------
// Il Worker non esegue Python: il runner locale reclama il job più vecchio (claim), rinnova il
// lease con heartbeat, carica l'mp4 in Libreria e chiude con complete. Lease scaduto = runner
// morto: il job torna in coda. Massimo 3 tentativi, poi failed con errore in italiano semplice.
export const ENGINE_JOB_MAX_ATTEMPTS=3;
export const ENGINE_JOB_LEASE_MS=120000;
export const ENGINE_RUNNER_FRESH_MS=30000;
const runnerName=x=>word(x?.runner,60)||"runner-locale";
async function touchRunner(db,name,state,currentJob,now){
 await db.prepare("INSERT INTO engine_runner(id,name,state,current_job,updated_at) VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,state=excluded.state,current_job=excluded.current_job,updated_at=excluded.updated_at")
  .bind(name,state,currentJob,now).run();
}
export async function engineRunnerState(db,now=Date.now()){
 await ensureControlSchema(db);
 const row=await db.prepare("SELECT name,state,current_job,updated_at FROM engine_runner WHERE id=1").first();
 if(!row)return {online:false,name:null,state:"mai-visto",current_job:null,last_seen_at:null,age_s:null,
  hint:"Runner mai visto: accendilo sul computer con AION_ENGINE_TOKEN=… python3 studio/queue_runner.py — finché è spento i job restano in coda."};
 const ageMs=Math.max(0,now-row.updated_at),online=ageMs<=ENGINE_RUNNER_FRESH_MS;
 return {online,name:row.name,state:online?row.state:"offline",current_job:online?row.current_job:null,
  last_seen_at:row.updated_at,age_s:Math.round(ageMs/1000),
  hint:online?(row.current_job?"Runner acceso: sta lavorando al job "+row.current_job+".":"Runner acceso e in attesa: prende il prossimo job da solo.")
   :"Runner spento o irraggiungibile (ultimo segnale "+Math.round(ageMs/1000)+" s fa): i job in coda aspettano. Riaccendilo con AION_ENGINE_TOKEN=… python3 studio/queue_runner.py"};
}
async function reapStaleJobs(db,now){
 // Lease scaduto: se i tentativi sono finiti il job fallisce chiaro, altrimenti torna in coda.
 await db.prepare("UPDATE engine25d_jobs SET state='failed',lease_until=NULL,error=?,updated_at=? WHERE state='running' AND lease_until IS NOT NULL AND lease_until<? AND attempts>=?")
  .bind("Il runner si è fermato durante il render e i "+ENGINE_JOB_MAX_ATTEMPTS+" tentativi sono finiti. Controlla il computer del runner, poi premi Riprova.",now,now,ENGINE_JOB_MAX_ATTEMPTS).run();
 await db.prepare("UPDATE engine25d_jobs SET state='queued',lease_until=NULL,runner=NULL,error=?,updated_at=? WHERE state='running' AND lease_until IS NOT NULL AND lease_until<?")
  .bind("Il runner si è fermato a metà: il job è tornato in coda e riparte da solo.",now,now).run();
}
export async function claimEngineJob(db,x={},now=Date.now()){
 await ensureControlSchema(db);await reapStaleJobs(db,now);
 const name=runnerName(x);
 for(let tries=0;tries<5;tries++){
  const next=await db.prepare("SELECT id FROM engine25d_jobs WHERE state='queued' ORDER BY id LIMIT 1").first();
  if(!next){
   await touchRunner(db,name,"idle",null,now);
   return {job:null,queued:0,runner:await engineRunnerState(db,now)};
  }
  const row=await db.prepare("UPDATE engine25d_jobs SET state='running',attempts=attempts+1,runner=?,lease_until=?,heartbeat_at=?,error=NULL,updated_at=? WHERE id=? AND state='queued' RETURNING id,params,attempts,created_at")
   .bind(name,now+ENGINE_JOB_LEASE_MS,now,now,next.id).first();
  if(!row)continue; // un altro runner l'ha preso: prova il prossimo
  let raw={};try{raw=JSON.parse(row.params)}catch{}
  const params=normalizeEngineParams(raw);
  if(JSON.stringify(params)!==row.params)
   await db.prepare("UPDATE engine25d_jobs SET params=? WHERE id=?").bind(JSON.stringify(params),row.id).run();
  await touchRunner(db,name,"running",row.id,now);
  const queued=await db.prepare("SELECT COUNT(*) AS n FROM engine25d_jobs WHERE state='queued'").first();
  return {job:{id:row.id,params,attempt:row.attempts,max_attempts:ENGINE_JOB_MAX_ATTEMPTS,
   lease_until:now+ENGINE_JOB_LEASE_MS,created_at:row.created_at},queued:queued?.n??0};
 }
 await touchRunner(db,name,"idle",null,now);
 return {job:null,queued:0,runner:await engineRunnerState(db,now)};
}
async function ownedJob(db,x){
 const id=Number(x?.id);
 if(!Number.isInteger(id)||id<1)throw Error("Invalid job");
 const row=await db.prepare("SELECT id,params,state,attempts,runner,result FROM engine25d_jobs WHERE id=?").bind(id).first();
 if(!row)throw Error("Job not found");
 return row;
}
export async function heartbeatEngineJob(db,x={},now=Date.now()){
 await ensureControlSchema(db);
 const row=await ownedJob(db,x),name=runnerName(x);
 if(row.state!=="running")return {ok:false,state:row.state,hint:"Il job non è più in lavorazione (stato: "+row.state+")."};
 if(row.runner&&row.runner!==name)return {ok:false,state:row.state,runner:row.runner,hint:"Job assegnato a un altro runner ("+row.runner+"): questo runner deve fermarsi, niente doppioni."};
 const progress=x?.progress&&typeof x.progress==="object"?JSON.stringify(x.progress).slice(0,2000):null;
 await db.prepare("UPDATE engine25d_jobs SET lease_until=?,heartbeat_at=?,progress=COALESCE(?,progress),updated_at=? WHERE id=? AND state='running'")
  .bind(now+ENGINE_JOB_LEASE_MS,now,progress,now,row.id).run();
 await touchRunner(db,name,"running",row.id,now);
 return {ok:true,id:row.id,lease_until:now+ENGINE_JOB_LEASE_MS};
}
export async function completeEngineJob(db,x={},now=Date.now()){
 await ensureControlSchema(db);
 const row=await ownedJob(db,x),name=runnerName(x);
 const importId=Number(x?.import_id);
 if(!Number.isInteger(importId)||importId<1)throw Error("Invalid import");
 const imp=await db.prepare("SELECT id,title,state,stored FROM video_imports WHERE id=?").bind(importId).first();
 if(!imp)throw Error("Import not found");
 if(row.state==="done")return {ok:true,id:row.id,state:"done",import_id:importId,already:true};
 if(row.state!=="running")throw Error("Invalid job state: "+row.state);
 if(row.runner&&row.runner!==name)throw Error("Job owned by another runner: "+row.runner);
 const result={import_id:importId,title:imp.title,filename:word(x?.filename,180)||null,
  bytes:Number.isSafeInteger(Number(x?.bytes))?Number(x.bytes):null,
  seconds:Number(x?.seconds)>0?Number(x.seconds):null,
  thumbnail:word(x?.thumbnail,180)||null,metadata:word(x?.metadata,180)||null,finished_at:now};
 await db.prepare("UPDATE engine25d_jobs SET state='done',result=?,error=NULL,lease_until=NULL,heartbeat_at=?,updated_at=? WHERE id=?")
  .bind(JSON.stringify(result),now,now,row.id).run();
 await touchRunner(db,name,"idle",null,now);
 return {ok:true,id:row.id,state:"done",import_id:importId,result,
  hint:"Video pronto in Libreria (import "+importId+"): guardalo dal passo 4 e pubblicalo dal passo 3 quando vuoi."};
}
export async function failEngineJob(db,x={},now=Date.now()){
 await ensureControlSchema(db);
 const row=await ownedJob(db,x),name=runnerName(x);
 if(row.state==="running"&&row.runner&&row.runner!==name)
  return {ok:false,id:row.id,state:row.state,runner:row.runner,error:"Job assegnato a un altro runner ("+row.runner+"): fail ignorato, niente doppioni."};
 const why=word(x?.error,300)||"errore sconosciuto durante il render";
 const exhausted=row.attempts>=ENGINE_JOB_MAX_ATTEMPTS||x?.fatal===true;
 const state=exhausted?"failed":"queued";
 const error=exhausted
  ?"Render non riuscito dopo "+row.attempts+" tentativi: "+why+" — correggi la causa e premi Riprova."
  :"Tentativo "+row.attempts+" di "+ENGINE_JOB_MAX_ATTEMPTS+" non riuscito ("+why+"): il job torna in coda e riprova da solo.";
 await db.prepare("UPDATE engine25d_jobs SET state=?,error=?,lease_until=NULL,runner=NULL,updated_at=? WHERE id=?")
  .bind(state,error,now,row.id).run();
 await touchRunner(db,name,"idle",null,now);
 return {ok:true,id:row.id,state,attempts:row.attempts,error};
}
export async function retryEngineJob(db,x={},now=Date.now()){
 await ensureControlSchema(db);await reapStaleJobs(db,now);
 const row=await ownedJob(db,x);
 if(row.state==="queued"||row.state==="running")
  return {ok:true,id:row.id,state:row.state,hint:"Il job è già "+(row.state==="queued"?"in coda":"in lavorazione")+": non serve riprovarlo."};
 // Versione cloud leggera già pronta: Riprova la promuove a MP4 premium col runner.
 const prevResult=(()=>{try{return JSON.parse(row.result||"null")}catch{return null}})();
 if(row.state==="done"&&prevResult?.kind!=="cloud-svg")
  return {ok:true,id:row.id,state:"done",hint:"Il video premium è già in Libreria: non serve riprovarlo."};
 await db.prepare("UPDATE engine25d_jobs SET state='queued',attempts=0,error=NULL,runner=NULL,lease_until=NULL,updated_at=? WHERE id=?")
  .bind(now,row.id).run();
 return {ok:true,id:row.id,state:"queued",hint:"Job rimesso in coda: il runner lo prende appena è acceso."};
}

// --- Storyboard Workers AI (combo manuale, tetto giornaliero) ----------------------------------------------------
// Oggi NON attiva di proposito: il piano Cloudflare è paid e safeAI() in worker.mjs spegne Workers AI
// finché non c'è telemetria dei neuroni: senza, la zero-spesa non è garantita. Il percorso è pronto e
// limitato (solo su pressione di Master, tetto giornaliero duro); si accende con AION_STORYBOARD_AI=true
// solo dopo aver verificato la quota gratuita. AI Horde/HF restano combo manuali qui sopra.
export const STORYBOARD_DAILY_CAP_DEFAULT=10;
export function storyboardState(env={}){
 const cap=Math.min(50,Math.max(1,Number(env.AION_STORYBOARD_DAILY_CAP)||STORYBOARD_DAILY_CAP_DEFAULT));
 if(env.AION_STORYBOARD_AI!=="true"||typeof env.AI?.run!=="function")
  return {available:false,cap,model:env.AION_AI_MODEL||"@cf/google/gemma-4-26b-a4b-it",
   reason:"Storyboard Workers AI spento di proposito: piano Cloudflare paid senza telemetria neuroni, la quota gratuita non è verificabile e la zero-spesa non è garantita. Si accende a mano (AION_STORYBOARD_AI=true) solo dopo la verifica. Intanto: battute a mano, combo manuali Horde/HF per disegni e lastre."};
 return {available:true,cap,model:env.AION_AI_MODEL||"@cf/google/gemma-4-26b-a4b-it",reason:null};
}
export async function storyboardFromBrief(env,x={},now=Date.now()){
 const st=storyboardState(env);
 if(!st.available)return {...st,lines:null};
 const brief=word(x?.brief,600);
 if(!brief)throw Error("Invalid brief");
 await ensureControlSchema(env.DB);
 const day=new Date(now).toISOString().slice(0,10);
 const used=await env.DB.prepare("INSERT INTO ai_storyboard_usage(day,used) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET used=used+1 WHERE used<? RETURNING used")
  .bind(day,st.cap).first();
 if(!used)return {...st,available:false,lines:null,
  reason:"Tetto giornaliero storyboard raggiunto ("+st.cap+" al giorno): riprova domani, niente chiamate extra."};
 const out=await env.AI.run(st.model,{max_tokens:400,messages:[
  {role:"system",content:"Sei il regista di AION-STUDIO. Dal brief scrivi al massimo 6 battute brevi in italiano per un cartoon, una per riga, senza numerazione né commenti."},
  {role:"user",content:brief}]});
 const text=String(out?.response??out?.result?.response??"");
 const lines=text.split("\n").map(l=>word(l.replace(/^[-*\d.)\s]+/,""),90)).filter(Boolean).slice(0,6);
 if(!lines.length)throw Error("Invalid storyboard");
 return {...st,lines,used_today:used.used};
}

// Arricchimento IA FACOLTATIVO e MANUALE del piano descritto: parte solo se
// Master preme il pulsante e solo se la combo gratuita è verificata/attiva
// (stesso cancello zero-spesa dello storyboard). In ogni altro caso — spenta,
// tetto raggiunto, risposta illeggibile — torna il piano procedurale, che
// basta già per accodare il job: mai bloccante, mai automatico, mai a pagamento.
export async function describeWithOptionalAi(env,x={},now=Date.now()){
 const base=describePreview(x),st=storyboardState(env);
 if(!st.available)return {...base,ai:{used:false,reason:st.reason}};
 await ensureControlSchema(env.DB);
 const day=new Date(now).toISOString().slice(0,10);
 const used=await env.DB.prepare("INSERT INTO ai_storyboard_usage(day,used) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET used=used+1 WHERE used<? RETURNING used")
  .bind(day,st.cap).first();
 if(!used)return {...base,ai:{used:false,
  reason:"Tetto giornaliero IA gratuita raggiunto ("+st.cap+"): uso il piano procedurale, che è già pronto."}};
 try{
  const out=await env.AI.run(st.model,{max_tokens:400,messages:[
   {role:"system",content:"Sei il regista di AION-STUDIO. Dato un piano cartoon già capito, rispondi SOLO con JSON {\"title\":\"...\",\"beats\":[\"scena 1\",...]}: titolo breve in italiano e al massimo 6 scene brevi, una azione leggibile per scena, coerenti con personaggi ed esito del piano. Niente commenti."},
   {role:"user",content:JSON.stringify({descrizione:base.plan.description,
    tipo:base.plan.mode+"/"+base.plan.template,
    personaggi:base.plan.characters.map(c=>c.name+" ("+c.role+")"),
    esito:base.plan.outcome,scene_attuali:base.plan.beats.map(b=>b.label)})}]});
  const text=String(out?.response??out?.result?.response??"");
  const parsed=JSON.parse(text.slice(text.indexOf("{"),text.lastIndexOf("}")+1));
  const beats=(Array.isArray(parsed.beats)?parsed.beats:[])
   .map(b=>word(b,140)).filter(Boolean).slice(0,6);
  if(!beats.length)throw Error("empty");
  const plan={...base.plan,source:"procedurale+ia-gratuita-manuale",
   title:word(parsed.title,90)||base.plan.title,
   beats:beats.map((label,i)=>({at:Math.round(base.plan.duration*i/beats.length*10)/10,
    until:Math.round(base.plan.duration*(i+1)/beats.length*10)/10,label}))};
  plan.params={...base.plan.params,title:plan.title,
   lines:beats.map(b=>b.slice(0,90))};
  return {plan,summary:planSummary(plan),question:plan.question,
   ai:{used:true,used_today:used.used},
   hint:"Piano arricchito con l'IA gratuita (combo manuale): conferma e lo metto in coda."};
 }catch{
  return {...base,ai:{used:false,
   reason:"L'IA gratuita non ha risposto in modo leggibile: uso il piano procedurale, già pronto."}};
 }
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
 const row=await env.DB.prepare("INSERT INTO video_imports(source,title,url,filename,bytes,seconds,note,version,stored,state,purpose,publish_channels,social,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,1,'uploading',?,?,?,?,?) RETURNING id")
  .bind(v.source,v.title,v.url,v.filename,v.bytes,v.seconds,v.note,version,v.purpose,JSON.stringify(v.channels),JSON.stringify(v.social),now,now).first();
 return {id:row.id,version,part_bytes:PART_BYTES,parts:Math.ceil(v.bytes/PART_BYTES),got:0,state:"uploading",purpose:v.purpose,channels:v.channels,social:v.social};
}
export async function resumeImportUpload(env,x){
 await ensureControlSchema(env.DB);
 const row=await env.DB.prepare("SELECT id,version,bytes,got,state,filename FROM video_imports WHERE id=?").bind(Number(x?.id)).first();
 if(!row||row.state!=="uploading"||!row.version)throw Error("Import not found");
 return {id:row.id,version:row.version,part_bytes:PART_BYTES,parts:Math.ceil(row.bytes/PART_BYTES),got:row.got,state:row.state,filename:row.filename};
}
export async function receiveImportPart({env,request},now=Date.now()){
 if(!runnerAuthed(env,request))return reply({error:"Unauthorized"},401);
 const q=new URL(request.url).searchParams,id=Number(q.get("id")),part=Number(q.get("part")),version=q.get("version");
 await ensureControlSchema(env.DB);
 const row=await env.DB.prepare("SELECT version,bytes,got,state,purpose,publish_channels FROM video_imports WHERE id=?").bind(id).first();
 if(!env.VIDEO||!row||row.version!==version)return reply({error:"Not waiting for this video"},409);
 const parts=Math.ceil(row.bytes/PART_BYTES);
 if(["imported","queued","awaiting_review"].includes(row.state))return reply({state:row.state,got:row.got,parts,purpose:row.purpose});
 if(row.state!=="uploading")return reply({error:"Not waiting for this video"},409);
 const size=part===parts-1?row.bytes-PART_BYTES*(parts-1):PART_BYTES;
 if(!Number.isInteger(part)||part<0||part>=parts||Number(request.headers.get("Content-Length"))!==size)
  return reply({error:"Invalid part"},400);
 const data=await request.arrayBuffer();
 if(data.byteLength!==size)return reply({error:"Invalid part"},400);
 await env.VIDEO.put("video/"+version+"/"+part,data);
 const all=2**parts-1;
 const finalState=row.purpose==="review"?"awaiting_review":"imported";
 const done=await env.DB.prepare("UPDATE video_imports SET got=got|?,state=CASE WHEN got|?=? THEN ? ELSE 'uploading' END,updated_at=? WHERE id=? AND version=? AND state='uploading' RETURNING state,got")
  .bind(2**part,2**part,all,finalState,now,id,version).first();
 let queue=null;
 if(done?.state==="imported"&&row.purpose==="publish"){
  let channels=[];try{channels=JSON.parse(row.publish_channels||"[]")}catch{}
  if(channels.length)try{queue=await enqueuePublish(env.DB,{import_id:id,channels},env,now)}catch{}
 }
 return reply({state:queue?"queued":done?.state??finalState,got:done?.got??all,parts,purpose:row.purpose,queue});
}


// Legge un intervallo del video importato: dai pezzi in KV se caricato sul sito,
// altrimenti dall'URL pubblico con richiesta Range (o intero file se il server non la supporta).
export function importChunkReader(env,row,fetcher=fetch){
 return async(offset,length)=>{
  if(row.version&&env.VIDEO){
   const out=new Uint8Array(length);let done=0;
   while(done<length){
    const at=offset+done,part=Math.floor(at/PART_BYTES),inside=at-part*PART_BYTES;
    const data=await env.VIDEO.get("video/"+row.version+"/"+part,"arrayBuffer");
    if(!data)return null;
    const take=Math.min(length-done,data.byteLength-inside);
    if(take<=0)return null;
    out.set(new Uint8Array(data,inside,take),done);done+=take;
   }
   return out;
  }
  if(row.url){
   const r=await fetcher(row.url,{headers:{Range:"bytes="+offset+"-"+(offset+length-1)},
    redirect:"follow",signal:AbortSignal.timeout(60000)});
   if(![200,206].includes(r.status))return null;
   const data=new Uint8Array(await r.arrayBuffer());
   return r.status===206?data:data.slice(offset,offset+length);
  }
  return null;
 };
}

// Consumatore della coda canali per i video importati con scopo "publish": un passo a ogni giro
// dell'orologio, mai un invio doppio (asset e post restano scritti in coda), mai un successo finto.
export async function importQueueTick(env,{now=Date.now(),fetcher=fetch,origin="https://aion-control.mikistassi97.workers.dev"}={}){
 const direct=youtubeConnected(env);
 if(!env.DB||(!env.BUFFER_API_KEY&&!direct))return {did:"nothing",why:"no_channel_connected"};
 await ensureControlSchema(env.DB);
 // Solo righe che un percorso collegato può davvero servire: YouTube diretto, oppure Buffer.
 const servable=direct&&env.BUFFER_API_KEY?"1=1":direct?"q.channel='youtube'":"q.channel IN ('youtube','tiktok')";
 const row=await env.DB.prepare(`SELECT q.id,q.channel,q.state,q.asset,q.post_id,q.post_url,i.title,i.note,i.url,i.filename,i.version,i.bytes,i.seconds,i.stored,i.purpose,i.social
  FROM channel_queue q JOIN video_imports i ON i.id=q.import_id
  WHERE i.purpose='publish' AND q.state IN ('queued','connect_channel','needs_public_url','sent_to_buffer','uploading_youtube') AND ${servable}
  ORDER BY q.id LIMIT 1`).first();
 if(!row)return {did:"nothing"};
 const save=async(fields)=>{const keys=Object.keys(fields);
  await env.DB.prepare("UPDATE channel_queue SET "+keys.map(k=>k+"=?").join(",")+",updated_at=? WHERE id=?")
   .bind(...keys.map(k=>fields[k]),now,row.id).run();return {did:"queue",id:row.id,channel:row.channel,state:fields.state??row.state}};
 try{
  // YouTube diretto ha la precedenza quando collegato, tranne un invio Buffer già in volo:
  // quello si riconcilia con Buffer, mai un secondo upload dello stesso video.
  if(row.channel==="youtube"&&direct&&row.state!=="sent_to_buffer"){
   const step=await youtubeQueueStep(env,row,importChunkReader(env,row,fetcher),{fetcher,now});
   const {progress,...fields}=step;
   const out=await save(fields);
   return step.state==="uploading_youtube"?{...out,did:"waiting",progress}:out;
  }
  if(row.state==="sent_to_buffer"&&row.post_id){
   if(!env.BUFFER_API_KEY)return {did:"waiting",id:row.id,channel:row.channel,state:"sent_to_buffer"};
   const st=await postState(env.BUFFER_API_KEY,row.post_id,fetcher);
   if(st.state==="sent")return save({state:"sent",post_url:st.url??null,error:null});
   if(st.state==="error")return save({state:"error",error:st.error});
   return {did:"waiting",id:row.id,channel:row.channel,state:"sent_to_buffer"};
  }
  if(!BUFFER_CHANNELS.includes(row.channel))
   return save({state:"connect_channel",error:"Questo canale non passa dal percorso Buffer attuale (YouTube/TikTok): collegalo o scegli un altro canale."});
  const found=await channelsOf(env.BUFFER_API_KEY,fetcher),channel=found[row.channel];
  if(!channel?.ready)return save({state:"connect_channel",error:"Canale da collegare o ricollegare su Buffer."});
  let asset=decodeSession(row.asset)?null:row.asset;
  if(!asset){
   const url=row.url||(row.version&&env.AION_VIEW_TOKEN
    ?origin+await videoLink(env.AION_VIEW_TOKEN,row,(Math.floor(now/21600000)+2)*21600000):null);
   if(!url)return save({state:"needs_public_url",error:"Serve l'URL pubblico del video perché Buffer lo possa prendere."});
   const up=await uploadVideo(env.BUFFER_API_KEY,{url,filename:row.filename||"aion-video.mp4",organization:channel.organization},fetcher);
   asset=up.id;await save({asset,state:"queued",error:null});
   if(!up.ready)return {did:"waiting",id:row.id,channel:row.channel,state:"queued"};
  }else{
   const st=await assetState(env.BUFFER_API_KEY,{id:asset,organization:channel.organization},fetcher);
   if(st==="failed")return save({state:"error",asset:null,error:"Buffer non ha letto il video."});
   if(st!=="ready")return {did:"waiting",id:row.id,channel:row.channel,state:"queued"};
  }
  let social=null;try{social=JSON.parse(row.social||"null")}catch{}
  const caption=social?.captions?.[row.channel];
  const meta=generatePublishMetadata(row);const text=(caption?.text||meta.platforms[row.channel]?.description||meta.platforms.tiktok.description).slice(0,900);
  const post=await createPost(env.BUFFER_API_KEY,{service:row.channel,channel:channel.id,asset,title:caption?.title||meta.title,text},fetcher);
  if(post.later)return {did:"waiting",id:row.id,channel:row.channel,state:"queued"};
  if(post.state==="queued")return save({state:"sent_to_buffer",post_id:post.id,error:null});
  return save({state:post.state==="error"?"error":"unsure",error:post.error??"Buffer non ha confermato"});
 }catch(e){
  return save({state:e.denied?"connect_channel":"queued",error:String(e.message).slice(0,200)});
 }
}


// --- Monitor live del motore -----------------------------------------------------------------------------------
// Il runner locale (motore v3) riporta qui lo stato JSON ogni pochi secondi; la pagina #engine-live
// lo mostra con anteprime dei frame. Contratto completo: docs/motore-live.md.
// Onestà prima di tutto: "live" solo se l'ultimo report è fresco (<=30 s) e lo stato è running.
// Anteprime leggere: massimo 6 thumbnail data-URL piccole, una sola riga in D1 sovrascritta.
export const ENGINE_PHASES=["regista","storyboard","render","audio","qa","encode","pubblicazione"];
const PHASE_ALIASES={director:"regista",regia:"regista",boards:"storyboard",rendering:"render",
 sound:"audio",musica:"audio",quality:"qa",controllo:"qa",encoding:"encode",montaggio:"encode",
 publish:"pubblicazione",upload:"pubblicazione",done:"completato",completato:"completato",
 error:"errore",errore:"errore",waiting:"in-attesa","in-attesa":"in-attesa",idle:"in-attesa"};
export const ENGINE_LIVE_FRESH_MS=30000;
export const ENGINE_PREVIEW_MAX=6;
export const ENGINE_PREVIEW_MAX_CHARS=45000; // ~33 KB per thumbnail: 6 al massimo, niente esplosione KV/D1
const num=(v,min,max)=>{const n=Number(v);return Number.isFinite(n)?Math.min(max,Math.max(min,n)):null};
function cleanPreview(x){
 const image=String(x?.image??x?.data_url??x?.src??"");
 if(!/^data:image\/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$/.test(image)||image.length>ENGINE_PREVIEW_MAX_CHARS)return null;
 return {frame:num(x?.frame,0,1e9),at:num(x?.at,0,4e12),image};
}
// Scheda video virtuale (studio/vgpu_25d.py rack_status): stato compatto e
// onesto dal runner; campi tagliati come tutto il resto del contratto live.
function cleanVgpu(v){
 if(!v||typeof v!=="object")return null;
 const cache=v.cache&&typeof v.cache==="object"?Object.fromEntries(
  Object.entries(v.cache).slice(0,6).map(([k,c])=>[word(k,40),
   c&&typeof c==="object"?{hit:num(c.hit,0,1e9),miss:num(c.miss,0,1e9),
    hit_rate:num(c.hit_rate,0,1),bytes:num(c.bytes,0,1e12)}:num(c,0,1e12)])):{};
 return {backend:word(v.backend,80)||null,gpu_reale:v.gpu_reale===true,
  encoder:word(v.encoder,40)||null,encoder_hardware:v.encoder_hardware===true,
  cpu_core:num(v.cpu_core,0,1024),ram_disponibile_mb:num(v.ram_disponibile_mb,0,1e7),
  worker_consigliati:num(v.worker_consigliati,0,64),workers:num(v.workers,0,64),
  quality:["draft","standard","premium"].includes(v.quality)?v.quality:null,
  qa_media:num(v.qa_media,0,100),qa_trend:num(v.qa_trend,-100,100),
  cache,verdetto_it:word(v.verdetto_it,400)||null};
}
// Rack tool software/animazione (studio/software_studio_25d.py +
// animation_tools_25d.py): stati onesti dal runner, mai tool finti pronti.
const TOOL_STATUSES=["pronto","mancante","troppo_pesante","da_verificare"];
function cleanToolRack(v){
 if(!v||typeof v!=="object")return null;
 const tools=Array.isArray(v.tools)?v.tools.slice(0,28).map(t=>({
  id:word(t?.id,40)||null,name:word(t?.name,80)||"tool",
  status:TOOL_STATUSES.includes(t?.status)?t.status:"da_verificare",
  status_label_it:word(t?.status_label_it,60)||null,
  version:word(t?.version,80)||null,source:word(t?.source,60)||null,
  phases:Array.isArray(t?.phases)?t.phases.slice(0,10).map(p=>word(p,30)).filter(Boolean):[]
 })).filter(t=>t.id):[];
 const routes=Array.isArray(v.routes)?v.routes.slice(0,12).map(r=>({
  phase:word(r?.phase,30)||null,phase_label_it:word(r?.phase_label_it,80)||null,
  chosen:word(r?.chosen,40)||null,chosen_label_it:word(r?.chosen_label_it,160)||null,
  reason_it:word(r?.reason_it,240)||null})).filter(r=>r.phase):[];
 if(!tools.length&&!routes.length)return null;
 const counts=v.counts&&typeof v.counts==="object"?Object.fromEntries(
  TOOL_STATUSES.map(k=>[k,num(v.counts[k],0,1000)??0])):null;
 return {engine:word(v.engine,60)||null,counts,tools,routes,
  ram_disponibile_mb:num(v.system?.ram_available_mb,0,1e7)};
}
export function validateEngineLive(x,now=Date.now()){
 if(!x||typeof x!=="object")throw Error("Invalid live state");
 const phaseRaw=word(x.phase,30).toLowerCase();
 const phase=ENGINE_PHASES.includes(phaseRaw)?phaseRaw:PHASE_ALIASES[phaseRaw];
 if(!phase)throw Error("Invalid phase");
 const statusRaw=word(x.status,20).toLowerCase();
 const status=["running","idle","done","error"].includes(statusRaw)?statusRaw
  :phase==="completato"?"done":phase==="errore"?"error":phase==="in-attesa"?"idle":"running";
 const frame=num(x.frame,0,1e9),total=num(x.total_frames??x.totalFrames,0,1e9);
 let percent=num(x.percent,0,100);
 if(percent==null&&frame!=null&&total>0)percent=Math.round(1000*frame/total)/10;
 if(status==="done")percent=100;
 const job=x.job&&typeof x.job==="object"?{id:word(x.job.id,60)||null,title:word(x.job.title,160)||null}
  :{id:null,title:word(x.job,160)||null};
 const workers=Array.isArray(x.workers)?x.workers.slice(0,16).map(w=>typeof w==="object"
   ?{name:word(w.name,60)||"worker",state:word(w.state,40)||"attivo",detail:word(w.detail,160)||null}
   :{name:word(w,60),state:"attivo",detail:null})
  :num(x.workers,0,64)!=null?[{name:"worker paralleli",state:String(num(x.workers,0,64))+" attivi",detail:null}]:[];
 const queue=Array.isArray(x.queue)?x.queue.slice(0,20).map(q=>typeof q==="object"
   ?{id:word(q.id,60)||null,title:word(q.title,160)||"Video in coda",mode:word(q.mode,40)||null}
   :{id:null,title:word(q,160),mode:null}):[];
 const log=Array.isArray(x.log)?x.log.slice(-30).map(l=>word(typeof l==="object"?(l.text??l.message):l,300)).filter(Boolean):[];
 const previews=[...(Array.isArray(x.previews)?x.previews:[]),...(x.preview?[x.preview]:[])]
  .map(cleanPreview).filter(Boolean).slice(-ENGINE_PREVIEW_MAX);
 return {job,mode:word(x.mode,60)||null,template:word(x.template,60)||null,
  brief:word(x.brief,600)||null,description:word(x.description,600)||null,
  plan:sanitizePlan(x.plan),phase,status,
  scene:x.scene==null?null:word(x.scene,80),shot:x.shot==null?null:word(x.shot,80),
  frame,total_frames:total,percent,eta_s:num(x.eta_s??x.eta,0,86400),
  elapsed_s:num(x.elapsed_s??x.elapsed,0,86400),workers,queue,log,previews,
  vgpu:cleanVgpu(x.vgpu??x.rack?.virtual_gpu?.vgpu),
  tool_rack:cleanToolRack(x.software_rack??x.tool_rack),
  // updated_at del runner è informativo; la freschezza si misura sull'arrivo al server.
  runner_updated_at:word(x.updated_at,40)||null,updated_at:now};
}
export async function reportEngineLive(db,x,now=Date.now()){
 const state=validateEngineLive(x,now);await ensureControlSchema(db);
 // Le anteprime si accumulano (ultime 6 per frame) così la striscia mostra il cartone che nasce,
 // anche se ogni report ne manda una sola. Un nuovo job riparte pulito.
 const prevRow=await db.prepare("SELECT state FROM engine_live WHERE id=1").first();
 let prev=null;try{prev=prevRow?JSON.parse(prevRow.state):null}catch{}
 const sameJob=prev&&(prev.job?.id&&state.job.id?prev.job.id===state.job.id:prev.job?.title===state.job.title);
 if(sameJob&&prev.previews?.length){
  const byFrame=new Map(prev.previews.map(p=>[String(p.frame??p.image.slice(-24)),p]));
  for(const p of state.previews)byFrame.set(String(p.frame??p.image.slice(-24)),p);
  state.previews=[...byFrame.values()].sort((a,b)=>(a.frame??0)-(b.frame??0)).slice(-ENGINE_PREVIEW_MAX);
 }
 await db.prepare("INSERT INTO engine_live(id,state,updated_at) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state,updated_at=excluded.updated_at")
  .bind(JSON.stringify(state),now).run();
 return {ok:true,updated_at:now,previews:state.previews.length};
}
export async function engineLiveSnapshot(env,now=Date.now()){
 const db=env.DB;await ensureControlSchema(db);
 const [row,jobs]=await db.batch([
  db.prepare("SELECT state,updated_at FROM engine_live WHERE id=1"),
  db.prepare("SELECT id,params,state,attempts,error,created_at FROM engine25d_jobs WHERE state IN ('queued','running') ORDER BY id LIMIT 10")]);
 let state=null;try{state=row.results[0]?JSON.parse(row.results[0].state):null}catch{}
 const queuedJobs=jobs.results.map(j=>{let params={};try{params=JSON.parse(j.params)}catch{}
  return {id:j.id,title:params.title||"Video del motore",mode:params.mode||null,state:j.state,attempts:j.attempts??0,error:j.error||null,created_at:j.created_at,classification:classifyEngineJob(params),fuel:fuelPlan(params).map(f=>({phase:f.phase,source:f.source,mode:f.mode})),
   description:params.description||null,plan:sanitizePlan(params.plan),
   summary:params.plan?planSummary(sanitizePlan(params.plan)):null}});
 const runner=await engineRunnerState(db,now);
 const alwaysOn=await alwaysOnState(env,now).catch(()=>null);
 // Il piano capito si vede nel monitor anche se il runner (vecchio) non lo
 // riporta: lo prendiamo dai metadati del job in lavorazione/in coda.
 if(state&&!state.plan){
  const cur=queuedJobs.find(j=>String(j.id)===String(state.job?.id))
   ??queuedJobs.find(j=>j.state==="running")??queuedJobs[0];
  if(cur?.plan){state.plan=cur.plan;state.description=cur.description;
   if(!state.brief)state.brief=cur.description}}
 if(!state)return {live:false,state:null,last_activity_at:null,age_s:null,queuedJobs,runner,alwaysOn,server_at:now,
  hint:"Nessun runner ha ancora riportato lo stato: il motore non sta lavorando adesso (o il runner locale è spento)."};
 const ageMs=Math.max(0,now-state.updated_at),fresh=ageMs<=ENGINE_LIVE_FRESH_MS;
 const live=fresh&&state.status==="running";
 return {live,state,last_activity_at:state.updated_at,age_s:Math.round(ageMs/1000),queuedJobs,runner,alwaysOn,server_at:now,
  hint:live?"Il runner sta riportando lo stato adesso."
   :state.status==="done"&&fresh?"Ultimo video completato dal runner."
   :state.status==="error"&&fresh?"Il runner ha segnalato un errore: leggi il log."
   :"Nessun runner attivo adesso: questa è l'ultima attività riportata, non è live."};
}
export async function controlSnapshot(env,now=Date.now()){
 const db=env.DB;await ensureControlSchema(db);
 const [imports,queue,jobs]=await db.batch([
  db.prepare("SELECT id,source,title,url,filename,bytes,seconds,note,version,got,stored,state,purpose,publish_channels,social,created_at FROM video_imports ORDER BY id DESC LIMIT 30"),
  db.prepare("SELECT q.id,q.import_id,q.channel,q.state,q.error,q.post_url,q.updated_at,i.title FROM channel_queue q JOIN video_imports i ON i.id=q.import_id ORDER BY q.id DESC LIMIT 40"),
  db.prepare("SELECT id,params,state,result,error,attempts,runner,heartbeat_at,created_at,updated_at FROM engine25d_jobs ORDER BY id DESC LIMIT 15")]);
 return {
  objective:"Fare video direttamente, importarli e pubblicarli. Nient'altro consuma giri automatici.",
  sources:VIDEO_SOURCES,purposes:VIDEO_PURPOSES,socialPresets:SOCIAL_PRESETS,combos:SECONDARY_COMBOS,disabledAI:DISABLED_AI,engine:ENGINE25D,
  youtube:youtubeSetup(env),
  channels:CHANNELS_PANEL.map(c=>{
   if(c.id==="youtube"&&youtubeConnected(env))
    return {...c,via:"Diretto (API YouTube)",connected:true,state:"collegato in modo diretto, senza Buffer"};
   if(env.BUFFER_API_KEY&&BUFFER_CHANNELS.includes(c.id))
    return {...c,via:"Buffer",connected:true,state:"collegato via Buffer"};
   return {...c,connected:false,
    state:c.id==="youtube"?"da collegare: diretto YouTube (guida sotto) o Buffer":"da collegare su Buffer"};
  }),
  imports:await Promise.all(imports.results.map(async v=>{const metadata=generatePublishMetadata(v);return {...v,metadata,title:isTmpName(v.title)?metadata.title.replace(/ #shorts$/,""):v.title,purpose:v.purpose||"publish",
   purposeName:purposeOf(v.purpose).name,
   channels:(()=>{try{return JSON.parse(v.publish_channels||"[]")}catch{return[]}})(),
   social:(()=>{try{return JSON.parse(v.social||"null")}catch{return null}})(),
   parts:v.bytes?Math.ceil(v.bytes/PART_BYTES):0,
   src:v.stored&&v.version&&env.AION_VIEW_TOKEN?await videoLink(env.AION_VIEW_TOKEN,v,(Math.floor(now/21600000)+2)*21600000):v.url}})),
  queue:queue.results,
  engineJobs:jobs.results.map(j=>{let params={},result=null;try{params=JSON.parse(j.params)}catch{}try{result=j.result?JSON.parse(j.result):null}catch{}
   const np=normalizeEngineParams(params);return {...j,params:np,result,classification:classifyEngineJob(np)}}),
  runner:await engineRunnerState(db,now),
  alwaysOn:await alwaysOnState(env,now).catch(()=>null),
  storyboard:storyboardState(env),
  guide:siteGuide(env,{imports:imports.results,queue:queue.results,engineJobs:jobs.results}),
  at:now
 };
}

async function readJson(request){
 const raw=await request.text();if(raw.length>16000)throw Error("Too large");
 return JSON.parse(raw||"{}");
}

export async function controlPanelRequest({env,request},now=Date.now()){
 const path=new URL(request.url).pathname;
 // Il runner locale riporta lo stato live con il token dashboard o un segreto dedicato
 // (ENGINE_RUNNER_TOKEN nei segreti del Worker, mai nel repository). La lettura resta dashboard.
 if(path===ENGINE_LIVE_PATH&&request.method==="POST"){
  if(!runnerAuthed(env,request))return reply({error:"Unauthorized"},401);
  try{
   const raw=await request.text();
   if(raw.length>400000)throw Error("Too large");
   return reply(await reportEngineLive(env.DB,JSON.parse(raw||"{}"),now));
  }catch(e){
   const known=/^Invalid|^Too large/.test(e.message);
   return reply({error:known?e.message:"Engine live unavailable"},known?400:503);
  }
 }
 // Azioni del runner locale (claim/heartbeat/complete/fail, apertura upload e pezzi):
 // token dashboard o ENGINE_RUNNER_TOKEN. Creazione job, retry, storyboard e pubblicazione
 // restano solo dashboard: il runner non può accodare né pubblicare da solo.
 const isRunnerAction=async()=>{
  if(path===IMPORT_PART_PATH&&request.method==="PUT")return true;
  if(request.method!=="POST"||![ENGINE25D_PATH,IMPORT_PATH].includes(path))return false;
  try{const peek=await request.clone().json();
   return path===ENGINE25D_PATH?["claim","heartbeat","complete","fail"].includes(peek?.action)
    :["open","resume"].includes(peek?.action)}catch{return false}
 };
 if(!authed(env,request)&&!(runnerAuthed(env,request)&&await isRunnerAction()))
  return reply({error:"Unauthorized"},401);
 try{
  if(request.method==="GET"&&path===ENGINE_LIVE_PATH)return reply(await engineLiveSnapshot(env,now));
  if(request.method==="GET"&&(path===CONTROL_PATH||path===IMPORT_PATH||path===ENGINE25D_PATH))
   return reply(await controlSnapshot(env,now));
  if(path===IMPORT_PART_PATH&&request.method==="PUT")return receiveImportPart({env,request},now);
  if(request.method!=="POST")return reply({error:"Method not allowed"},405);
  const x=await readJson(request);
  if(path===IMPORT_PATH&&x?.action==="publish")return reply(await enqueuePublish(env.DB,x,env,now));
  if(path===IMPORT_PATH&&x?.action==="open")return reply(await openImportUpload(env,x,now));
  if(path===IMPORT_PATH&&x?.action==="resume")return reply(await resumeImportUpload(env,x));
  if(path===IMPORT_PATH)return reply(await registerImport(env.DB,{...x,env},now));
  if(path===ENGINE25D_PATH&&x?.action==="claim")return reply(await claimEngineJob(env.DB,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="heartbeat")return reply(await heartbeatEngineJob(env.DB,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="complete")return reply(await completeEngineJob(env.DB,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="fail")return reply(await failEngineJob(env.DB,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="retry")return reply(await retryEngineJob(env.DB,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="storyboard")return reply(await storyboardFromBrief(env,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="describe")return reply(describePreview(x));
  if(path===ENGINE25D_PATH&&x?.action==="describe-ai")return reply(await describeWithOptionalAi(env,x,now));
  if(path===ENGINE25D_PATH&&x?.action==="describe-queue")return reply(await queueDescribedJob(env.DB,x,now));
  if(path===ENGINE25D_PATH)return reply(await queueEngineJob(env.DB,x,now));
  return reply({error:"Not found"},404);
 }catch(e){
  const known=/^Invalid|^Missing|^Import not found|^Job not found|^Too large|^Video store full|^No video store/.test(e.message);
  return reply({error:known?e.message:"Control panel unavailable"},known?400:503);
 }
}
