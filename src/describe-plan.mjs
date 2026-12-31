// Descrivi il video che vuoi: parser italiano a regole, zero chiavi, zero spesa.
// Mirko descrive il video in parole sue; qui capiamo modo/template, personaggi,
// ambientazione, vincitore/esito, mossa speciale, umore, stile, durata e formato,
// e produciamo un piano leggibile + i parametri motore pronti da accodare.
// Mai bloccante: se manca qualcosa si usano default sensati (dichiarati nel piano)
// e al massimo si propone UNA domanda semplice con due chip. L'eventuale IA
// gratuita è solo un arricchimento manuale opzionale (control-panel.mjs):
// questo parser procedurale funziona sempre, da solo, offline.
// Specchio Python: studio/describe_25d.py (stessi esempi, stessi campi chiave).

export const DESCRIBE_EXAMPLES=[
 "Cavernicolo contro gorilla nell'arena, vince il cavernicolo con una mossa speciale, 25 secondi",
 "Gara nel vulcano, il criceto vince al fotofinish",
 "Episodio caccia: due cavernicoli, bufalo, tigre che guarda, scimmie che rubano la preda",
 "Cavaliere contro drago di notte, vince il drago, 30 secondi",
 "Gara nelle caramelle, la papera vince con lo scatto finale, divertente",
 "Episodio salvataggio sulla spiaggia al tramonto, 40 secondi",
];

const HUMANS={cavernicolo:"Cavernicolo",guerriero:"Guerriero",cavaliere:"Cavaliere",
 arciere:"Arciere",mago:"Mago"};
const MONSTERS={gorilla:"Gorilla",tigre:"Tigre",bufalo:"Bufalo",orco:"Orco",drago:"Drago"};
const RACERS={banana:"Banana",criceto:"Criceto",fragola:"Fragola",gorilla:"Gorilla",
 pinguino:"Pinguino",cipolla:"Cipolla",papera:"Papera",aion:"AION"};
const ALL_RACERS=Object.keys(RACERS);

// Lessico: id -> radici/sinonimi (testo normalizzato senza accenti).
const LEX={
 cavernicolo:["cavernicol","primitiv","uomo delle caverne","homo sapiens"],
 guerriero:["guerrier","soldato","barbaro","vichingo"],
 cavaliere:["cavalier","knight","paladino"],
 arciere:["arcier","con l arco","con arco"],
 mago:["mago","stregone","wizard","incantatore"],
 gorilla:["gorilla"], // niente "scimmione": confonde con le scimmie della caccia
 tigre:["tigre","tigri"],
 bufalo:["bufalo","bufali","bisonte","bisonti"],
 orco:["orco","orchi","ogre"],
 drago:["drago","draghi","dragon"],
 banana:["banana"],criceto:["criceto","criceti","hamster"],
 fragola:["fragola","fragole"],pinguino:["pinguino","pinguini"],
 cipolla:["cipolla","cipolle"],papera:["papera","papere","anatra","anatre","duck"],
 aion:["aion"],scimmie:["scimmia","scimmie","scimmiette"],
};
const NAMES={...HUMANS,...MONSTERS,...RACERS,scimmie:"Scimmie"};

export const normalizeText=s=>String(s??"").toLowerCase()
 .normalize("NFD").replace(/[\u0300-\u036f]/g,"")
 .replace(/['’`]/g," ").replace(/[^a-z0-9: ]+/g," ").replace(/\s+/g," ").trim();

function editDistance(a,b){
 if(Math.abs(a.length-b.length)>2)return 99;
 const dp=Array.from({length:b.length+1},(_,i)=>i);
 for(let i=1;i<=a.length;i++){let prev=dp[0];dp[0]=i;
  for(let j=1;j<=b.length;j++){const t=dp[j];
   dp[j]=Math.min(dp[j]+1,dp[j-1]+1,prev+(a[i-1]===b[j-1]?0:1));prev=t}}
 return dp[b.length];
}
// Presenza con tolleranza ai refusi: radice contenuta, oppure parola vicina
// (distanza 1 da 5 lettere, 2 da 8) — "caverniccolo", "gorila", "vulacno" capiti.
function has(text,tokens,stems){
 for(const stem of stems){
  if(stem.includes(" ")){if(text.includes(stem))return true;continue}
  if(text.includes(stem))return true;
  const tol=stem.length>=8?2:stem.length>=5?1:0;
  if(tol&&tokens.some(t=>Math.abs(t.length-stem.length)<=tol&&editDistance(t,stem)<=tol))
   return true;
 }
 return false;
}
const NUM_WORDS={un:1,uno:1,una:1,due:2,tre:3,quattro:4,cinque:5,sei:6,sette:7,
 otto:8,nove:9,dieci:10,undici:11,dodici:12,quindici:15,venti:20,venticinque:25,
 trenta:30,quaranta:40,quarantacinque:45,cinquanta:50,sessanta:60};
const numOf=w=>/^\d+$/.test(w)?Number(w):NUM_WORDS[w]??null;

function countBefore(text,tokens,stems){
 // "due cavernicoli", "3 scimmie": numero subito prima del personaggio.
 for(let i=0;i<tokens.length;i++){
  if(!stems.some(s=>!s.includes(" ")&&(tokens[i].startsWith(s)||
      (s.length>=5&&editDistance(tokens[i],s)<=1))))continue;
  const n=i>0?numOf(tokens[i-1]):null;
  if(n&&n>=1&&n<=20)return n;
 }
 return 1;
}

const SETTINGS=[
 ["arena","AION ARENA (colosseo, folla, torce)",["arena","colosseo","anfiteatro","ring"]],
 ["vulcano","Circuito del vulcano (lava e cenere)",["vulcano","lava","eruzione"]],
 ["savana","Savana all'alba",["savana","prateria"]],
 ["foresta","Foresta fitta",["foresta","bosco","giungla","alberi"]],
 ["spiaggia","Spiaggia sul mare",["spiaggia","mare","isola"]],
 ["neve","Pista di neve e ghiaccio",["neve","ghiaccio","inverno","polo"]],
 ["deserto","Deserto con cactus",["deserto","sabbia","dune"]],
 ["caramelle","Mondo di caramelle",["caramelle","caramella","dolci","zucchero","lecca"]],
 ["neon","Città neon di notte",["neon","citta","metropoli"]],
 ["fantasy","Regno fantasy col castello",["fantasy","castello","regno magico","fiaba"]],
];
const THEME_OF={vulcano:"vulcano",neve:"neve",deserto:"deserto",caramelle:"caramelle",
 neon:"neon",fantasy:"fantasy",foresta:"fantasy",spiaggia:"fantasy",savana:"deserto"};

const SPECIAL_MOVES=[
 ["mossa speciale","mossa speciale"],["colpo speciale","colpo speciale"],
 ["super colpo","super colpo"],["salto mortale","salto mortale"],
 ["pugno di fuoco","pugno di fuoco"],["clava rotante","clava rotante"],
 ["tornado","tornado rotante"],["turbo","turbo finale"],
 ["scatto finale","scatto finale"],["ruggito","ruggito finale"],
 ["fulmine","fulmine dal cielo"],["meteora","meteora"],
];

function parseDuration(text,tokens){
 const m=text.match(/(\d{1,3})\s*(secondi|secondo|sec|s)\b/);
 if(m)return {seconds:Number(m[1]),said:true};
 for(let i=0;i<tokens.length-1;i++){
  const n=numOf(tokens[i]);
  if(n&&["secondi","secondo","sec"].includes(tokens[i+1]))return {seconds:n,said:true};
 }
 if(has(text,tokens,["mezzo minuto"]))return {seconds:30,said:true};
 if(has(text,tokens,["un minuto","1 minuto"]))return {seconds:60,said:true};
 if(has(text,tokens,["cortissimo","molto corto"]))return {seconds:10,said:true};
 if(has(text,tokens,["corto","breve","short"]))return {seconds:15,said:true};
 if(has(text,tokens,["lunghissimo","molto lungo","epico"]))return {seconds:50,said:true};
 if(has(text,tokens,["lungo"]))return {seconds:45,said:true};
 return {seconds:null,said:false};
}

function seedOf(text){
 let h=7;for(const c of text)h=(h*31+c.charCodeAt(0))%999983;return h;
}

export function parseDescription(raw,overrides={}){
 const description=String(raw??"").replace(/\s+/g," ").trim().slice(0,600);
 const text=normalizeText(description),tokens=text.split(" ").filter(Boolean);
 const H=stems=>has(text,tokens,stems);
 const understood=[],defaults=[];

 // Personaggi citati (in ordine di comparsa).
 const found=[];
 for(const [id,stems] of Object.entries(LEX)){
  if(!H(stems))continue;
  const at=Math.min(...stems.map(s=>{const i=text.indexOf(s.split(" ")[0]);
   return i<0?1e9:i}));
  found.push({id,name:NAMES[id],at,count:countBefore(text,tokens,stems)});
 }
 found.sort((a,b)=>a.at-b.at);
 const ids=found.map(f=>f.id);
 const human=ids.find(id=>id in HUMANS)??null;
 const monster=ids.find(id=>id in MONSTERS)??null;
 const racersFound=ids.filter(id=>id in RACERS);

 // Punteggi di modo/template: parole chiave + contesto personaggi.
 const episodeSaid=H(["episodio","puntata","serie","cartone","cartoon"]);
 const score={
  gara:(H(["gara","corsa","gran premio","circuito","piloti","pilota","fotofinish","foto finish","podio","sorpasso","sorpassi"])?3:0)
       +(racersFound.length>=2?1:0),
  caccia:(H(["caccia","cacciare","preda","chi mangia","pascola"])?3:0)
       +((ids.includes("bufalo")&&ids.includes("scimmie"))?2:0),
  inseguimento:(H(["inseguimento","insegue","inseguono","fugge","fuga","tesoro"])?3:0),
  salvataggio:(H(["salvataggio","salva","salvare","aiuto","soccorso"])?3:0),
  contest:(H(["contest","concorso","talent","prova di ballo","gara di ballo","gara di canto"])?3:0),
  arena:(H(["arena","contro","vs","scontro","combatte","combattono","lotta","battaglia","duello","sfida"])?2:0)
       +(human&&monster?2:0),
  film:(H(["film","3v3","squadre","squadra contro"])?3:0),
 };
 if(H(["gara di ballo","gara di canto"]))score.gara=0; // è un contest, non una corsa
 // "episodio caccia ... contro ..." resta caccia: la parola-template esplicita
 // con "episodio" pesa più del semplice "contro" tra due personaggi.
 if(episodeSaid)for(const t of ["caccia","inseguimento","salvataggio","contest"])
  if(H([t]))score[t]+=2;
 let mode,template=null;
 const best=Object.entries(score).sort((a,b)=>b[1]-a[1])[0];
 if(best[1]===0){mode="presentazione"}
 else if(best[0]==="gara"&&!episodeSaid){mode="gara"}
 else if(best[0]==="arena"&&!episodeSaid){mode="arena"}
 else if(best[0]==="film"){mode="film";template="battaglia-squadre"}
 else{mode="cartone";template=best[0]==="gara"?"gara":best[0]}
 if(mode==="gara")template="gran-premio";
 if(mode==="arena")template="scontro-arena";
 if(mode==="presentazione")template="presentazione";

 // Ambientazione.
 const settingHit=SETTINGS.find(([,,stems])=>H(stems));
 let setting=settingHit?{id:settingHit[0],label:settingHit[1]}
  :mode==="arena"||mode==="film"?{id:"arena",label:"AION ARENA (colosseo, folla, torce)"}
  :template==="caccia"?{id:"savana",label:"Savana all'alba"}
  :template==="inseguimento"?{id:"foresta",label:"Foresta fitta"}
  :template==="salvataggio"?{id:"spiaggia",label:"Spiaggia sul mare"}
  :template==="contest"?{id:"neon",label:"Città neon di notte"}
  :mode==="gara"?{id:"vulcano",label:"Circuito del vulcano (lava e cenere)"}
  :{id:"fantasy",label:"Regno fantasy col castello"};
 if(!settingHit&&mode!=="presentazione")defaults.push("ambientazione: "+setting.label);

 // Vincitore / esito: "vince X", "X vince", "vittoria di X", "perde X", pareggio.
 let winner=null,outcome=null;
 const winnerPatterns=[/vince (?:il |la |lo |l )?([a-z]+)/,/([a-z]+) vince/,
  /vittoria (?:di|del|della) ([a-z]+)/,/vincitore (?:e|è) (?:il |la )?([a-z]+)/];
 for(const re of winnerPatterns){
  const m=text.match(re);if(!m)continue;
  const id=Object.keys(LEX).find(k=>has(m[1],[m[1]],LEX[k]));
  if(id){winner=id;break}
  if(["umano","eroe"].includes(m[1])&&human)winner=human;
  if(["mostro","bestia"].includes(m[1])&&monster)winner=monster;
 }
 if(!winner){
  const m=text.match(/perde (?:il |la |lo )?([a-z]+)/);
  if(m){const loser=Object.keys(LEX).find(k=>has(m[1],[m[1]],LEX[k]));
   if(loser&&human&&monster)winner=loser===human?monster:human;
   if(loser&&mode==="gara")winner=racersFound.find(r=>r!==loser)??null}
 }
 if(H(["pareggio","pari","nessuno vince"]))outcome="pareggio sul filo di lana";
 if(H(["fotofinish","foto finish","sul filo"]))outcome=winner?"vince "+NAMES[winner]+" al fotofinish":"fotofinish";
 if(winner)understood.push("vince "+NAMES[winner]);

 const specialHit=SPECIAL_MOVES.find(([stem])=>H([stem]));
 const specialMove=specialHit?specialHit[1]
  :(mode==="arena"||template==="arena")?"mossa speciale":null;
 if(specialHit)understood.push("mossa: "+specialMove);

 // Luce, umore, stile, tecnica.
 let lighting=H(["notte","notturno","buio"])?"notte"
  :H(["tramonto","alba","sera","crepuscolo"])?"tramonto":"giorno";
 let mood=lighting;
 if(H(["festa","divertente","comico","buffo","gag","risate"]))mood="festa";
 const classic=H(["stile disney","disney","classico animato","film animato classico","cartoni disney","dipinto","pittorico","stile dipinto"]);
 if(classic)understood.push("stile: classico animato AION (appeal da film animato, personaggi e identita' nostri)");
 const visual_style=classic?"classico-animato-aion":"aion-rubber-hose";
 const style=classic?"classico animato AION":"Stile AION Rubber-Hose";
 const technique=H(["plastilina","stop motion","a scatti"])?"plastilina a scatti (stop-motion)"
  :H(["pixel","8 bit","retro game"])?"pixel art animata"
  :H(["acquerello","pittura"])?"acquerello animato"
  :"2.5D cartoonesco (motore AION)";
 const weather=H(["pioggia","piove"])?"pioggia"
  :setting.id==="neve"?"neve":setting.id==="vulcano"?"cenere"
  :mood==="festa"?"coriandoli":"nessuno";
 const grading=style==="epico"?"cinema":setting.id==="neon"?"neon":"vivace";

 // Durata e formato.
 const dur=parseDuration(text,tokens);
 const defaultDur={arena:25,gara:30,cartone:35,film:45,presentazione:15}[mode];
 let duration=Math.min(60,Math.max(5,dur.seconds??defaultDur));
 if(!dur.said)defaults.push("durata: "+duration+" secondi");
 if(dur.said&&duration!==dur.seconds)defaults.push("durata limitata a "+duration+" secondi (massimo del pannello)");
 let format=H(["quadrato","1 1","instagram post"])?"quadrato"
  :H(["orizzontale","16 9","schermo intero","tv"])?"orizzontale":"verticale";
 if(!H(["quadrato","orizzontale","verticale","9 16","16 9","1 1"]))
  defaults.push("formato: verticale 9:16 (short/reel)");

 // Serie / episodio / titolo citato.
 let episode=1,series=mode==="film"?"AION FILM":"AION CARTOONS";
 if(H(["astronauta","teleport","teletrasporto","pianeta","spazio","alieno","aion orbit"])){
  series="AION ORBIT";
  understood.push("serie: AION ORBIT (astronauta che si teleporta, pianeta diverso e cosa assurda ogni episodio, niente voci: gag visive)");
 }
 const epM=text.match(/(?:episodio|puntata|ep) (\d{1,3}|[a-z]+)/);
 if(epM){const n=numOf(epM[1]);if(n&&n>=1&&n<=999){episode=n;understood.push("episodio "+n)}}
 const quoted=description.match(/[«“"]([^»”"]{2,60})[»”"]/);
 const titleM=description.match(/titolo[:\s]+(.{2,60})$/i);
 let title=quoted?.[1]?.trim()||titleM?.[1]?.trim()||null;

 // Personaggi con ruolo, completando coi default del modo.
 const roleOf=f=>{
  if(template==="caccia"){
   if(f.id==="bufalo")return "preda";
   if(f.id==="tigre")return H(["guarda","osserva","aspetta"])?"osserva e aspetta":"rivale";
   if(f.id==="scimmie")return H(["rubano","ruba","rubare"])?"rubano la preda":"banda";
   if(f.id in HUMANS)return "cacciatore";
  }
  if(mode==="gara")return f.id===winner?"vincitore":"pilota";
  if(mode==="arena"||template==="arena")return f.id===winner?"vincitore":"sfidante";
  return "protagonista";
 };
 let characters=found.map(f=>({id:f.id,name:f.name,count:f.count,role:roleOf(f)}));
 const humanId=human??"cavernicolo",monsterId=monster??"gorilla";
 if(mode==="arena"||template==="arena"||mode==="film"){
  if(!human){characters.unshift({id:humanId,name:NAMES[humanId],count:1,role:"sfidante"});
   defaults.push("umano: "+NAMES[humanId])}
  if(!monster){characters.push({id:monsterId,name:NAMES[monsterId],count:1,role:"sfidante"});
   defaults.push("mostro: "+NAMES[monsterId])}
 }
 if(template==="caccia"&&!characters.length)
  characters=[{id:"cavernicolo",name:"Cavernicolo",count:2,role:"cacciatore"},
   {id:"bufalo",name:"Bufalo",count:1,role:"preda"},
   {id:"tigre",name:"Tigre",count:1,role:"osserva e aspetta"},
   {id:"scimmie",name:"Scimmie",count:3,role:"rubano la preda"}];
 if(mode==="presentazione"&&!characters.length)
  characters=[{id:"aion",name:"AION",count:1,role:"presentatore"}];
 characters=characters.slice(0,8);

 // Vincitore di default (dichiarato, mai nascosto).
 if(!winner&&!outcome){
  if(mode==="gara"){winner=racersFound[0]??"criceto";
   defaults.push("vincitore: "+NAMES[winner]+" (il tuo preferito)")}
  else if(mode==="arena"||template==="arena"){winner=humanId;
   defaults.push("vincitore: "+NAMES[winner])}
 }
 if(mode==="gara"&&winner&&!(winner in RACERS))winner="criceto";
 if((mode==="arena"||template==="arena")&&winner&&![humanId,monsterId].includes(winner))
  winner=humanId;

 if(!title){
  title=mode==="arena"||template==="arena"?NAMES[humanId]+" vs "+NAMES[monsterId]
   :mode==="gara"?"Gran Premio "+setting.label.split(" (")[0].replace("Circuito del ","del ")
   :template==="caccia"?"Chi mangia stasera?"
   :template==="inseguimento"?"Inseguimento nella "+setting.id
   :template==="salvataggio"?"Salvataggio sulla spiaggia"
   :template==="contest"?"Il grande contest AION"
   :mode==="film"?"La Battaglia delle Tre Stelle"
   :description?description.slice(0,60):"AION presenta";
 }

 // Beat/scene con tempi (una azione leggibile per beat).
 const who=id=>NAMES[id]??id;
 const beatLabels=
  mode==="arena"||template==="arena"?[
   "Presentazione: "+who(humanId)+" e "+who(monsterId)+" entrano in "+setting.label.split(" (")[0],
   "Primo scambio: "+who(monsterId)+" parte forte",
   "Rimonta di "+who(humanId)+" tra la folla che urla",
   "Mossa speciale: "+(specialMove??"colpo decisivo"),
   "KO e posa del vincitore: "+who(winner??humanId)]
  :mode==="gara"?[
   "Presentazione piloti sul circuito ("+setting.label.split(" (")[0].toLowerCase()+")",
   "Semaforo e partenza a razzo","Sorpassi e ostacoli in pista",
   "Turbo finale: "+who(winner??"criceto")+" rimonta",
   /fotofinish/.test(outcome??"")?"Fotofinish: vince "+who(winner??"criceto")+" per un muso!"
    :"Arrivo e podio: vince "+who(winner??"criceto")]
  :template==="caccia"?[
   "Il bufalo pascola tranquillo nella savana",
   "I cavernicoli si avvicinano piano piano",
   "La tigre guarda e aspetta il momento giusto",
   "Le scimmie rubano la preda: rissa comica!",
   "Finale: chi mangia stasera?"]
  :template==="inseguimento"?["Il tesoro viene rubato","Inseguimento a perdifiato",
   "Trappole e salti sul fiume","Cattura del ladro","Festa finale"]
  :template==="salvataggio"?["Grido d'aiuto dalla spiaggia","L'eroe corre a salvare",
   "Il mostro blocca la strada","Idea geniale","Salvataggio e abbraccio finale"]
  :template==="contest"?["Presentazione dei concorrenti","Prima prova",
   "Gag comica inattesa","Prova finale","Giudizio e premio"]
  :mode==="film"?["Apertura epica in AION ARENA","Le squadre si schierano 3 contro 3",
   "Escalation: scambi e mosse speciali","Climax: il colpo decisivo",
   "Payoff e cliffhanger del prossimo episodio"]
  :["AION saluta e presenta","Il momento clou","Finale col sorriso"];
 const beats=beatLabels.map((label,i)=>({
  at:Math.round(duration*i/beatLabels.length*10)/10,
  until:Math.round(duration*(i+1)/beatLabels.length*10)/10,label}));

 // Fiducia + al massimo UNA domanda, solo se davvero ambiguo. Non blocca mai.
 const signals=(best[1]>0?1:0)+(characters.length?1:0)+(settingHit?1:0)+(winner?1:0);
 const confidence=signals>=3?"alta":signals===2?"media":"bassa";
 let question=null;
 if(mode==="presentazione"&&description.length<80)
  question={text:"Che tipo di video vuoi?",
   options:[{label:"Scontro in arena",overrides:{mode:"arena"}},
    {label:"Gara con fotofinish",overrides:{mode:"gara"}},
    {label:"Episodio caccia",overrides:{mode:"cartone",template:"caccia"}}]};

 const plan={version:1,source:"procedurale",description,title,mode,template,
  series,episode,characters,setting,
  human:humanId,monster:monsterId,
  racers:mode==="gara"?ALL_RACERS:undefined,
  winner:winner?{id:winner,name:who(winner)}:null,
  outcome:outcome??(winner?"vince "+who(winner):null),
  special_move:specialMove,mood,lighting,style,technique,visual_style,
  duration,format,beats,confidence,question,understood,defaults};

 // Chip di modifica / risposta alla domanda: override semplici e sicuri.
 const ov=overrides&&typeof overrides==="object"?overrides:{};
 if(ov.mode&&["arena","gara","cartone","film","presentazione"].includes(ov.mode))
  return parseDescription(description+" "+({arena:"scontro in arena",gara:"gara",
   cartone:"episodio "+(ov.template??"caccia"),film:"film",
   presentazione:"presentazione"}[ov.mode]),
   {...ov,mode:undefined,template:undefined});
 if(Number.isFinite(Number(ov.duration))&&ov.duration!=null)
  plan.duration=Math.min(60,Math.max(5,Number(ov.duration)));
 if(["verticale","quadrato","orizzontale"].includes(ov.format))plan.format=ov.format;
 if(["giorno","tramonto","notte","festa"].includes(ov.mood)){
  plan.mood=ov.mood;if(ov.mood!=="festa")plan.lighting=ov.mood}
 if(ov.winner&&NAMES[ov.winner]){
  if(plan.mode==="gara"&&ov.winner in RACERS)plan.winner={id:ov.winner,name:NAMES[ov.winner]};
  else if([plan.human,plan.monster].includes(ov.winner))
   plan.winner={id:ov.winner,name:NAMES[ov.winner]};
  if(plan.winner)plan.outcome="vince "+plan.winner.name;
 }
 if(typeof ov.title==="string"&&ov.title.trim())plan.title=ov.title.trim().slice(0,90);
 plan.beats=beatLabels.map((label,i)=>({
  at:Math.round(plan.duration*i/beatLabels.length*10)/10,
  until:Math.round(plan.duration*(i+1)/beatLabels.length*10)/10,label}));

 plan.params=planToParams(plan);
 return plan;
}

export function planToParams(plan){
 const winnerParam=plan.mode==="gara"?(plan.winner?.id??"criceto")
  :(plan.mode==="arena"||plan.template==="arena"||plan.mode==="film")
   ?(plan.winner?.id===plan.monster?"mostro":"umano"):"criceto";
 return {
  title:plan.title,
  lines:plan.beats.map(b=>b.label.slice(0,90)).slice(0,12),
  duration:plan.duration,mood:plan.mood,seed:seedOf(plan.description||plan.title),
  camera:"normale",fog:plan.lighting==="notte"?0.25:0.12,sparks:90,
  mode:plan.mode,
  story_template:["arena","gara","caccia","inseguimento","salvataggio","contest"]
   .includes(plan.template)?plan.template:"arena",
  episode:plan.episode,series:plan.series,
  human:plan.human,monster:plan.monster,
  theme:THEME_OF[plan.setting?.id]??"vulcano",
  winner:winnerParam,
  racers:ALL_RACERS.join(","),
  hud:"completo",replay:/fotofinish/.test(plan.outcome??"")?"si":"no",
  lighting:plan.lighting,grading:plan.style==="epico"?"cinema":"vivace",
  weather:plan.setting?.id==="vulcano"?"cenere":plan.mood==="festa"?"coriandoli":"nessuno",
  shake:"leggera",format_preset:plan.format,
  quality:"standard",render_quality:"standard",
  audio_mode:"completo",music_tempo:plan.style==="epico"?"lento":"veloce",
  captions:"si",subtitle:plan.outcome??"",
  visual_style:plan.visual_style??"aion-rubber-hose",
  sprite_style:plan.visual_style==="classico-animato-aion"?"dipinto":"rubber-hose",
  fluid_preset:"fluido",pipeline:plan.visual_style==="classico-animato-aion"?"painted-layered":"rubber-hose-layered",painted_assets:"auto",layered_cel:"si",
  thumbnail:"si",metadata:"si",contact_sheet:"si",
  cinematography:"si",depth_of_field:"si",
 };
}

// Piano salvato nei metadati del job: whitelist + limiti, niente oggetti enormi.
export function sanitizePlan(x){
 if(!x||typeof x!=="object")return null;
 const s=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n)||null;
 const list=(v,n,fn)=>Array.isArray(v)?v.slice(0,n).map(fn).filter(Boolean):[];
 const plan={
  version:1,source:s(x.source,30)??"procedurale",
  description:s(x.description,600),title:s(x.title,120),
  mode:s(x.mode,30),template:s(x.template,40),
  series:s(x.series,60),episode:Math.min(999,Math.max(1,Number(x.episode)||1)),
  characters:list(x.characters,8,c=>c&&typeof c==="object"
   ?{id:s(c.id,30),name:s(c.name,40),count:Math.min(20,Math.max(1,Number(c.count)||1)),
     role:s(c.role,60)}:null),
  setting:x.setting&&typeof x.setting==="object"
   ?{id:s(x.setting.id,30),label:s(x.setting.label,120)}:null,
  winner:x.winner&&typeof x.winner==="object"
   ?{id:s(x.winner.id,30),name:s(x.winner.name,40)}:null,
  outcome:s(x.outcome,120),special_move:s(x.special_move,80),
  mood:s(x.mood,30),lighting:s(x.lighting,30),style:s(x.style,60),
  technique:s(x.technique,80),visual_style:s(x.visual_style,40),
  duration:Math.min(120,Math.max(1,Number(x.duration)||0))||null,
  format:s(x.format,30),
  beats:list(x.beats,10,b=>b&&typeof b==="object"
   ?{at:Number(b.at)||0,until:Number(b.until)||0,label:s(b.label,160)}:null),
  confidence:s(x.confidence,20),
  understood:list(x.understood,10,v=>s(v,120)),
  defaults:list(x.defaults,10,v=>s(v,160)),
 };
 return plan.title||plan.description?plan:null;
}

export function planSummary(plan){
 if(!plan)return "";
 const chars=(plan.characters??[]).map(c=>(c.count>1?c.count+" ":"")+c.name).join(", ");
 return [plan.title,plan.mode+(plan.template?" · "+plan.template:""),chars,
  plan.setting?.label,plan.outcome,
  plan.duration?plan.duration+" s":null,plan.format].filter(Boolean).join(" · ");
}
