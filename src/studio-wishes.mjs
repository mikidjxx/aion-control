import {ownedIn} from "./studio-roles.mjs";
// What Master may add to an idea in the dashboard: everything is optional, and only what is written reaches the roles.
// The lists are the same as in public/index.html (a test compares them).
export const GENRES=["avventura","azione","fantasy","fantascienza","mistero","commedia","sentimentale","sport","vita quotidiana","paura leggera"];
export const TONES=["epico","teso","misterioso","divertente","tenero","malinconico","luminoso"];
export const PACES=["veloce","medio","lento"];
export const WISH_SCHEMA="CREATE TABLE IF NOT EXISTS studio_wishes(story INTEGER PRIMARY KEY,wishes TEXT NOT NULL)";
const invalid=()=>{throw Error("Invalid idea")};
const word=(v,n)=>{if(v==null)return "";if(typeof v!=="string")invalid();return v.replace(/\s+/g," ").trim().slice(0,n)};
const pick=(v,set)=>v==null||v===""?"":set.includes(v)?v:invalid();
const rows=(v,max)=>v==null?[]:Array.isArray(v)&&v.length<=max?v:invalid();
// Only the fields that were filled in, or null.
export function cleanWishes(x,total){
 if(x==null)return null;
 if(typeof x!=="object"||Array.isArray(x))invalid();
 const people=rows(x.personaggi,3).map(p=>{if(!p||typeof p!=="object")invalid();return {nome:word(p.nome,24),voce:pick(p.voce,["f","m"]),descrizione:word(p.descrizione,300)}}).filter(p=>p.nome||p.voce||p.descrizione);
 const episodes=rows(x.episodi,12).slice(0,total).map((t,i)=>({episodio:i+1,cosa_succede:word(t,400)})).filter(e=>e.cosa_succede);
 const out={genere:pick(x.genere,GENRES),tono:pick(x.tono,TONES),ritmo:pick(x.ritmo,PACES),ambiente:word(x.ambiente,400),finale:word(x.finale,400),evita:word(x.evita,300),
  personaggi:people.map(p=>Object.fromEntries(Object.entries(p).filter(([,v])=>v))),episodi:episodes};
 const kept=Object.fromEntries(Object.entries(out).filter(([,v])=>v.length));
 return Object.keys(kept).length?kept:null;
}
const FIELDS={plan:["genere","tono","ritmo","ambiente","finale","evita","personaggi","episodi"],idea:["genere","tono","evita"],script:["genere","tono","ritmo","evita"],board:["tono","ritmo","evita"],sound:["tono","ritmo"],edit:["tono","ritmo"],meta:["evita"]};
// Each role receives the wishes its trade can follow; an episode sees its own part, and only the last one the ending.
export function wishesFor(stage,wishes,number=1,total=1){
 if(!wishes)return {};
 const out=Object.fromEntries((FIELDS[stage]??[]).filter(k=>wishes[k]).map(k=>[k,wishes[k]]));
 if(stage==="idea"||stage==="script"){
  const here=wishes.episodi?.find(e=>e.episodio===number)?.cosa_succede;if(here)out.cosa_succede=here;
  if(wishes.finale&&number===total)out.finale=wishes.finale;
 }
 return Object.keys(out).length?{richieste_dell_autore:out}:{};
}
const HOW={
 plan:"Genere, tono, ritmo e ambiente sono quelli chiesti. Ogni personaggio chiesto è un protagonista con il suo nome (se il nome ha più parole, usane una), la sua descrizione e la sua voce. La trama di ogni episodio indicato racconta ciò che succede secondo l'autore, nello stesso episodio; gli episodi non indicati li inventi tu, coerenti con gli altri. Il finale chiesto chiude l'ultimo episodio.",
 idea:"L'idea dell'episodio racconta cosa_succede e, se c'è, porta al finale chiesto.",
 script:"Il copione mostra cosa_succede e, se c'è, il finale chiesto. Ritmo veloce: il pericolo entra subito e ogni battuta cambia la situazione; ritmo lento: più attesa e sguardi.",
 board:"Ritmo veloce: più azioni e inquadrature dinamiche; ritmo lento: inquadrature più ampie e gesti calmi.",
 sound:"Ritmo veloce: ritmo medio di almeno 1 e pause in media non oltre 0.35 secondi; ritmo lento: pause in media di almeno 0.4 secondi. La musica segue il tono.",
 edit:"Ritmo veloce: poche scene ferme e forza più alta; ritmo lento: movimenti dolci.",
 meta:"Non nominare ciò che l'autore vuole evitare."};
const mean=a=>a.reduce((n,x)=>n+x,0)/a.length;
const parts=s=>s.toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean);
// What code can check by itself; the rest is judged by the Controllore.
export function wishFaults(stage,v,w){
 const out=[];
 if(stage==="plan")for(const p of w.personaggi??[]){
  if(!p.nome&&p.voce&&!v.protagonisti.some(x=>x.voce===p.voce))out.push("Serve un protagonista con voce "+p.voce+", chiesto dall'autore.");
  // A name that belongs to somebody else is never used, even when it is asked for.
  if(!p.nome||ownedIn(p.nome).length||parts(p.nome).includes("ospite"))continue;
  const found=v.protagonisti.find(x=>parts(x.nome).some(n=>parts(p.nome).includes(n)));
  if(!found)out.push("Manca tra i protagonisti "+p.nome+", chiesto dall'autore.");
  else if(p.voce&&found.voce!==p.voce)out.push("La voce di "+found.nome+" deve essere "+p.voce+".");
 }
 if(stage==="sound"&&w.ritmo){
  const pause=mean(v.righe.map(r=>r.pausa)),pace=mean(v.righe.map(r=>r.ritmo));
  if(w.ritmo==="veloce"&&pause>.35)out.push("Le pause sono in media di "+pause.toFixed(2)+" secondi: l'autore vuole un ritmo veloce, massimo 0.35.");
  if(w.ritmo==="veloce"&&pace<1)out.push("La voce è lenta: l'autore vuole un ritmo veloce, in media almeno 1.");
  if(w.ritmo==="lento"&&pause<.4)out.push("Le pause sono troppo brevi: l'autore vuole un ritmo lento, in media almeno 0.4 secondi.");
 }
 return out;
}
// The brief of a role, with the author's wishes added: the same words reach who writes and who checks.
export function withWishes(role,stage,input){
 const w=input.richieste_dell_autore;if(!w)return role;
 return {...role,ask:role.ask+" In richieste_dell_autore ci sono le scelte creative dell'autore della storia: vanno rispettate tutte e prevalgono sulle regole generali di genere, tono e ritmo, mai su lunghezze, chiavi e divieti. "+HOW[stage],
  criteria:role.criteria+", rispetto di ogni richiesta dell'autore",check:(v,x)=>[...role.check(v,x),...wishFaults(stage,v,w)]};
}

