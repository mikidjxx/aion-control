// Pubblicazione diretta su YouTube, senza Buffer: YouTube Data API v3 con upload resumable.
// Il video parte dallo storage del sito (pezzi in KV) o da un URL pubblico letto a intervalli.
// Credenziali solo nei segreti del Worker (YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN):
// mai nel repository, mai in chat, mai nel pannello. Guida: docs/youtube-diretto.md
export const YT_SECRETS=["YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"];
export const YT_CHUNK=5*1048576; // multiplo di 256 KiB, come chiede il protocollo resumable di Google
const TOKEN_URL="https://oauth2.googleapis.com/token";
const UPLOAD_URL="https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status";
export const YT_SCOPE="https://www.googleapis.com/auth/youtube.upload";

const word=(v,n=200)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
// kind: auth_expired (serve rifare il collegamento), quota (riprovare domani), refused (YouTube ha detto no),
// later (errore temporaneo), unsure (esito ignoto: non ritentare alla cieca e duplicare).
const fault=(message,kind="refused")=>Object.assign(Error(word(message)),{kind});

export function youtubeSetup(env={}){
 const missing=YT_SECRETS.filter(k=>!env[k]);
 return {connected:missing.length===0,missing,secrets:YT_SECRETS,scope:YT_SCOPE,
  privacy:["public","unlisted","private"].includes(env.YT_PRIVACY)?env.YT_PRIVACY:"public",
  steps:[
   "Vai su console.cloud.google.com con l'account Google del canale YouTube e crea un progetto (es. aion-control).",
   "In \"API e servizi → Libreria\" abilita \"YouTube Data API v3\".",
   "In \"API e servizi → Schermata consenso OAuth\" configura l'app (esterna) e mettila \"In produzione\": in modalità test il refresh token scade dopo 7 giorni.",
   "In \"Credenziali\" crea un ID client OAuth di tipo \"Applicazione web\" e aggiungi come URI di reindirizzamento https://developers.google.com/oauthplayground",
   "Apri developers.google.com/oauthplayground, ingranaggio in alto a destra: spunta \"Use your own OAuth credentials\" e incolla Client ID e Client Secret del passo prima.",
   "Nel riquadro degli scope incolla "+YT_SCOPE+" , premi \"Authorize APIs\" e accedi col canale YouTube giusto.",
   "Premi \"Exchange authorization code for tokens\" e copia il Refresh token che compare.",
   "Su Cloudflare: Workers & Pages → aion-control → Settings → Variables and Secrets: aggiungi i tre segreti YT_CLIENT_ID, YT_CLIENT_SECRET e YT_REFRESH_TOKEN. Non incollarli mai in chat o nel codice.",
   "Torna qui: il canale YouTube risulta collegato in modo diretto e la coda carica da sola, senza Buffer."
  ],
  warnings:[
   "Quota gratuita: circa 10.000 unità al giorno, un upload ne costa circa 1.600: in pratica fino a ~6 video al giorno.",
   "Finché Google non verifica/audita il progetto API, YouTube può tenere i video caricati via API come privati anche se chiediamo \"pubblico\": è una regola di Google, il pannello mostra l'esito vero e il link.",
   "Il refresh token vale finché non revochi l'accesso: se smette di funzionare, il pannello dice \"collegamento scaduto\" e rifai solo i passi 5–8."
  ]};
}
export const youtubeConnected=env=>youtubeSetup(env).connected;

// Token di accesso tenuto solo in memoria del Worker, mai salvato: si rinnova col refresh token.
let cached=null;
export async function refreshAccessToken(env,fetcher=fetch,now=Date.now()){
 const setup=youtubeSetup(env);
 if(!setup.connected)throw fault("YouTube diretto non collegato: mancano i segreti "+setup.missing.join(", "),"auth_expired");
 if(cached&&cached.refresh===env.YT_REFRESH_TOKEN&&cached.exp>now+60000)return cached.token;
 const r=await fetcher(TOKEN_URL,{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},
  body:new URLSearchParams({client_id:env.YT_CLIENT_ID,client_secret:env.YT_CLIENT_SECRET,
   refresh_token:env.YT_REFRESH_TOKEN,grant_type:"refresh_token"}),
  redirect:"error",signal:AbortSignal.timeout(20000)}).catch(e=>{throw fault("Rete verso Google non riuscita: "+e.message,"later")});
 const x=await r.json().catch(()=>null);
 if(!r.ok||!x?.access_token){
  if(x?.error==="invalid_grant")throw fault("Collegamento YouTube scaduto o revocato: rifai i passi OAuth della guida e aggiorna YT_REFRESH_TOKEN.","auth_expired");
  if(r.status===429)throw fault("Google chiede di rallentare (429): riprovo al prossimo giro.","later");
  throw fault("Google non ha rinnovato l'accesso ("+r.status+(x?.error?": "+x.error:"")+").",r.status>=500?"later":"refused");
 }
 cached={token:x.access_token,refresh:env.YT_REFRESH_TOKEN,exp:now+(Number(x.expires_in)||3600)*1000};
 return cached.token;
}
export const _resetTokenCache=()=>{cached=null};

// Metadati dal record del video: caption YouTube già pronta (hashtag preset) se c'è, altrimenti titolo e note.
// Disclosure IA doppia: parole nella descrizione + flag containsSyntheticMedia dell'API.
export function youtubeMetadata(row,env={}){
 let social=row.social;if(typeof social==="string")try{social=JSON.parse(social)}catch{social=null}
 const caption=social?.captions?.youtube;
 const seconds=Number(row.seconds)||0;
 let title=word(caption?.title||row.title,100)||"AION STUDIO";
 if(seconds>0&&seconds<=180&&!/#shorts/i.test(title))title=word(title,92)+" #shorts";
 const tags=[...new Set([...(caption?.hashtags||social?.hashtags||[]).map(t=>String(t).replace(/^#+/,"").trim()).filter(Boolean),
  "aionstudio","animation","cartoon"])].slice(0,30);
 const description=(caption?.text||[row.title,row.note,"Made with AI.","#shorts #aionstudio #animation #aivideo"].filter(Boolean).join("\n")).slice(0,4900);
 return {
  snippet:{title,description,tags,categoryId:String(env.YT_CATEGORY_ID||"1"), // 1 = Film & Animation
   defaultLanguage:social?.lang==="it"?"it":"en"},
  status:{privacyStatus:youtubeSetup(env).privacy,selfDeclaredMadeForKids:false,
   containsSyntheticMedia:true,embeddable:true,license:"youtube"}
 };
}
export const youtubeMime=filename=>/\.mov$/i.test(filename??"")?"video/quicktime"
 :/\.webm$/i.test(filename??"")?"video/webm":"video/mp4";
export const youtubeUrl=id=>"https://www.youtube.com/shorts/"+id;

// Sessione resumable salvata nella colonna asset della coda, con prefisso yt1| per non confonderla
// con un asset Buffer: se il percorso cambia, l'altro percorso la ignora e riparte pulito.
export const encodeSession=(session,next)=>"yt1|"+next+"|"+session;
export function decodeSession(asset){
 const m=/^yt1\|(\d+)\|(https:\/\/\S+)$/.exec(String(asset??""));
 return m?{next:Number(m[1]),session:m[2]}:null;
}

async function googleError(r,what){
 const x=await r.json().catch(()=>null),e=x?.error,reason=e?.errors?.[0]?.reason||"";
 if(r.status===401||reason==="authError")return fault("Accesso YouTube rifiutato (401): collegamento da rifare.","auth_expired");
 if(reason==="quotaExceeded"||reason==="uploadLimitExceeded"||reason==="dailyLimitExceeded")
  return fault("Quota YouTube del giorno esaurita: il video resta in coda e riparte domani.","quota");
 if(r.status===429||reason==="rateLimitExceeded")return fault("YouTube chiede di rallentare (429): riprovo al prossimo giro.","later");
 if(r.status>=500)return fault(what+" non riuscito ("+r.status+"): riprovo al prossimo giro.","later");
 return fault(what+" rifiutato da YouTube ("+r.status+(e?.message?": "+word(e.message,140):"")+").","refused");
}

export async function initiateUpload(token,metadata,bytes,mime,fetcher=fetch){
 const r=await fetcher(UPLOAD_URL,{method:"POST",
  headers:{Authorization:"Bearer "+token,"Content-Type":"application/json",
   "X-Upload-Content-Length":String(bytes),"X-Upload-Content-Type":mime},
  body:JSON.stringify(metadata),redirect:"error",signal:AbortSignal.timeout(30000)})
  .catch(e=>{throw fault("Rete verso YouTube non riuscita: "+e.message,"later")});
 if(![200,201].includes(r.status))throw await googleError(r,"Avvio upload YouTube");
 const session=r.headers.get("Location");
 if(!session)throw fault("YouTube non ha dato la sessione di upload.","unsure");
 return session;
}

// Chiede alla sessione quanti byte ha già: è la verità per riprendere senza duplicare.
// 308 + Range = incompleto; 200/201 = video già creato (id nel corpo); 404/410 = sessione scaduta.
export async function queryUpload(session,total,fetcher=fetch){
 const r=await fetcher(session,{method:"PUT",headers:{"Content-Range":"bytes */"+total,"Content-Length":"0"},
  redirect:"error",signal:AbortSignal.timeout(30000)})
  .catch(e=>{throw fault("Rete verso YouTube non riuscita: "+e.message,"later")});
 if(r.status===308){
  const m=/bytes=0-(\d+)/.exec(r.headers.get("Range")||"");
  return {done:false,next:m?Number(m[1])+1:0};
 }
 if([200,201].includes(r.status)){
  const x=await r.json().catch(()=>null);
  if(x?.id)return {done:true,videoId:String(x.id)};
  throw fault("YouTube dice upload completo ma senza id: verifica sul canale prima di riprovare.","unsure");
 }
 if([404,410].includes(r.status))return {expired:true};
 throw await googleError(r,"Controllo upload YouTube");
}

export async function uploadChunk(session,data,offset,total,fetcher=fetch){
 const end=offset+data.byteLength-1;
 const r=await fetcher(session,{method:"PUT",
  headers:{"Content-Range":"bytes "+offset+"-"+end+"/"+total,"Content-Length":String(data.byteLength)},
  body:data,redirect:"error",signal:AbortSignal.timeout(120000)})
  .catch(e=>{throw fault("Rete verso YouTube non riuscita: "+e.message,"later")});
 if(r.status===308){
  const m=/bytes=0-(\d+)/.exec(r.headers.get("Range")||"");
  return {done:false,next:m?Number(m[1])+1:end+1};
 }
 if([200,201].includes(r.status)){
  const x=await r.json().catch(()=>null);
  if(x?.id)return {done:true,videoId:String(x.id)};
  throw fault("Upload finito ma YouTube non ha dato l'id: verifica sul canale prima di riprovare.","unsure");
 }
 if([404,410].includes(r.status))return {expired:true};
 throw await googleError(r,"Upload YouTube");
}

// Un passo della coda: avvia o riprende la sessione e manda UN pezzo (5 MiB) per giro d'orologio.
// Ritorna i campi da salvare in channel_queue; non finge mai un successo: "sent" solo con id YouTube vero.
export async function youtubeQueueStep(env,row,readChunk,{fetcher=fetch,now=Date.now()}={}){
 if(row.post_id)return {state:"sent",post_id:row.post_id,post_url:row.post_url||youtubeUrl(row.post_id),error:null};
 const total=Number(row.bytes);
 if(!Number.isSafeInteger(total)||total<1)
  return {state:"needs_public_url",error:"Per l'upload diretto YouTube serve il file caricato sul sito (dimensione nota): ricaricalo dalla pagina Importa."};
 try{
  const token=await refreshAccessToken(env,fetcher,now);
  let saved=decodeSession(row.asset),offset=0;
  if(saved){
   const q=await queryUpload(saved.session,total,fetcher);
   if(q.done)return {state:"sent",post_id:q.videoId,post_url:youtubeUrl(q.videoId),error:null};
   if(q.expired)saved=null;else offset=q.next;
  }
  if(!saved){
   const session=await initiateUpload(token,youtubeMetadata(row,env),total,youtubeMime(row.filename),fetcher);
   saved={session,next:0};offset=0;
  }
  if(offset>=total){ // tutti i byte mandati ma conferma non letta: la sessione decide, mai un duplicato
   const q=await queryUpload(saved.session,total,fetcher);
   if(q.done)return {state:"sent",post_id:q.videoId,post_url:youtubeUrl(q.videoId),error:null};
   offset=q.expired?0:q.next;
   if(q.expired)return {state:"queued",asset:null,error:"Sessione YouTube scaduta prima della conferma: riparto pulito al prossimo giro."};
  }
  const length=Math.min(YT_CHUNK,total-offset);
  const data=await readChunk(offset,length);
  if(!data||data.byteLength!==length)
   return {state:"error",error:"Pezzo del video mancante nello storage del sito ("+offset+"+"+length+"): ricarica il file."};
  const up=await uploadChunk(saved.session,data,offset,total,fetcher);
  if(up.done)return {state:"sent",asset:encodeSession(saved.session,total),post_id:up.videoId,post_url:youtubeUrl(up.videoId),error:null};
  if(up.expired)return {state:"queued",asset:null,error:"Sessione YouTube scaduta: riparto pulito al prossimo giro."};
  return {state:"uploading_youtube",asset:encodeSession(saved.session,up.next),error:null,
   progress:Math.round(100*up.next/total)};
 }catch(e){
  if(e.kind==="auth_expired")return {state:"connect_channel",error:e.message};
  if(e.kind==="quota")return {state:"queued",error:e.message};
  if(e.kind==="later")return {state:row.asset&&decodeSession(row.asset)?"uploading_youtube":"queued",error:e.message};
  if(e.kind==="unsure")return {state:"unsure",error:e.message};
  return {state:"error",error:e.message};
 }
}
