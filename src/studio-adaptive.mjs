// Adaptive short profile is versioned and captured when production starts. Existing
// episodes retain their original format, so recovery cannot silently invalidate assets.
export const SHORT_PROFILE="short-vertical-v1";
export const shortFormat=profile=>profile===SHORT_PROFILE;
export const durationForProfile=profile=>shortFormat(profile)?{min:15,max:20}:{min:61,max:120};
export const SHORT_ROWS=Object.freeze([5,6]);
export function shortScriptIssues(v){
 const lines=v?.battute??[],mute=lines.filter(b=>!b?.testo),spoken=lines.filter(b=>b?.testo),count=b=>String(b?.testo??"").split(/\s+/).filter(Boolean).length;
 const words=spoken.reduce((n,b)=>n+count(b),0),issues=[];
 if(lines.length<SHORT_ROWS[0]||lines.length>SHORT_ROWS[1])issues.push("Uno short richiede 5–6 scene, non un episodio lungo.");
 if(mute.length<2)issues.push("Almeno due scene devono mostrare un'azione, senza dialogo.");
 if(words>24||spoken.some(b=>count(b)>7))issues.push("Massimo 24 parole dette e 7 per battuta.");
 if(mute.some(b=>!Number.isFinite(b.durata)||b.durata<2||b.durata>3.5))issues.push("Ogni azione muta deve durare 2–3.5 secondi.");
 const estimated=2.8+mute.reduce((n,b)=>n+(b.durata||0),0)+spoken.reduce((n,b)=>n+count(b)/2.6+.2,0);
 if(estimated<14||estimated>21)issues.push("Durata stimata fuori dall'intervallo utile: "+estimated.toFixed(1)+" secondi.");
 return issues;
}
// Only executable routes can win. Account-only or diagnostic-only video entries
// are deliberately not production adapters. This exposes the decision without
// pretending that an unavailable text-to-video provider produced any footage.
export function chooseVideoRoute({direct=false,imageToVideo=false,workshop=false,requiresReference=false}={}){
 if(direct&&!requiresReference)return "text_to_video";
 if(imageToVideo)return "image_to_video";
 if(workshop)return "local_2_5d";
 return "awaiting_video_engine";
}
export const adaptivePlan=(profile,route=null)=>shortFormat(profile)?{
 profile,duration:durationForProfile(profile),scenes:SHORT_ROWS,video:route,
 phases:["plan","idea","script_board_bundle","direction_bundle","draw","move_or_local","render","quality","manual_release"]
}:{profile:"episode-v1",duration:durationForProfile(profile),video:route,phases:["plan","idea","script","board","sound","edit","meta","draw","move_or_local","render","quality","manual_release"]};

// Randomize the creative seed, never the provider or the cost decision. All seeds
// are original generic themes; the planner supplies distinct characters and story.
const themes=["fuga e inseguimento","commedia visiva","mistero con rivelazione","piccola sfida eroica","incontro fantastico","salvataggio inatteso","esplorazione avventurosa","sorpresa emotiva"];
const worlds=["foresta preistorica","metropoli fantastica","rovine sospese","oceano luminoso","deserto colorato","laboratorio immaginario","villaggio tra le nuvole","grotta cristallina","pianeta alieno","montagne innevate"];
const pick=(xs,random)=>xs[Math.min(xs.length-1,Math.max(0,Math.floor(random()*xs.length)))];
export function randomShortSeed(random=Math.random){return " Spunto creativo del turno: "+pick(themes,random)+" in "+pick(worlds,random)+". Inventane una storia distinta; non trattare lo spunto come una trama obbligatoria.";}

// A short is one package, not independent engine assignments. Each recipe names
// executable adapters; audio/render and independent QA remain the shared gates.
// Order encodes preference, not verified live availability.
export const SHORT_COMBOS=Object.freeze([
 {id:"groq-hf",writer:"groq",image:"Hugging Face",motion:"huggingface"},
 {id:"groq-pixel-hf",writer:"groq",image:"PixelSter",motion:"huggingface"},
 {id:"groq-pixel",writer:"groq",image:"PixelSter",motion:"pixelster"},
 {id:"kitani-sogni-hf",writer:"kitani",image:"Sogni",motion:"huggingface"},
 {id:"clod-sogni-pixel",writer:"clod",image:"Sogni",motion:"pixelster"},
 {id:"inferaft-pixel-agnes",writer:"inferaft",image:"PixelSter",motion:"agnes"},
 {id:"ovh-hf-agnes",writer:"ovhcloud",image:"Hugging Face",motion:"agnes"},
 {id:"freeai-hf",writer:"freeai",image:"Free.ai",motion:"huggingface"},
 {id:"requesty-edge-hf",writer:"requesty",image:"Cloudflare",motion:"huggingface"},
 {id:"sealion-pixel-agnes",writer:"sealion",image:"PixelSter",motion:"agnes"},
 {id:"groq-hf-ltx",writer:"groq",image:"Hugging Face",motion:"huggingface-ltx"},
 {id:"kitani-sogni-ltx",writer:"kitani",image:"Sogni",motion:"huggingface-ltx"},
 {id:"clod-pixel-ltx",writer:"clod",image:"PixelSter",motion:"huggingface-ltx"},
 {id:"groq-hf-ltx-fast",writer:"groq",image:"Hugging Face",motion:"huggingface-ltx-fast"},
 {id:"kitani-sogni-ltx-fast",writer:"kitani",image:"Sogni",motion:"huggingface-ltx-fast"},
 {id:"requesty-pixel-ltx-fast",writer:"requesty",image:"PixelSter",motion:"huggingface-ltx-fast"},
 {id:"kitani-horde-hf",writer:"kitani",image:"AI Horde",motion:"huggingface"},
].map(Object.freeze));

// Retain the current recipe when possible. A failed component is excluded from
// all recipes sharing it for this round; completed artifacts are never revisited.
export function shortComboChoice({stage,eligible,preferred=null,available={},state={},now=Date.now()}){
 if(state.pending||now<(state.nextAt??0))return {mode:"wait",provider:null,combo:null};
 if(!["writer","image","motion"].includes(stage))return {mode:"circle",provider:null,combo:null};
 const ready=new Set(eligible.filter(id=>!(state.visited??[]).includes(id)));
 const pending=stage==="writer"?["image","motion"]:stage==="image"?["motion"]:[];
 const ordered=[...SHORT_COMBOS].sort((a,b)=>Number(b.id===preferred)-Number(a.id===preferred));
 const combo=ordered.find(c=>ready.has(c[stage])&&pending.every(k=>available[k]===undefined||available[k].includes(c[k])));
 return combo?{mode:"combo",provider:combo[stage],combo:combo.id}:{mode:"circle",provider:null,combo:null};
}
export function rememberShortCombo(body,stage,choice,at){
 const prior=body.short_combo??{};
 // Keep actual completed outputs and only record changes of routing decision.
 const entry={stage,mode:choice.mode,combo:choice.combo??null,provider:choice.provider??null,at};
 const last=prior.history?.at(-1);
 body.short_combo={...prior,id:choice.combo??prior.id??null,mode:choice.mode,stage,provider:choice.provider??null,
  history:last&&last.stage===stage&&last.mode===entry.mode&&last.combo===entry.combo&&last.provider===entry.provider?prior.history:[...(prior.history??[]),entry].slice(-20)};
 return body.short_combo;
}
