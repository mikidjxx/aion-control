import {parseObject} from "../manager/complementary.mjs";
// The eight trades of the anime line. Each has a handbook, a brief, checks done by code and what a good result looks like.
// Handbooks are the starting point; what the roles learn by practice is kept in D1 and added to them.
export const SERIES=Object.freeze({
 title:"Il Tram di Mezzanotte",
 world:"Vespera, una città di canali e lanterne dove piove spesso. A mezzanotte passa un tram che si vede solo quando si è perso qualcosa. Ogni episodio: un ospite diverso, una cosa persa diversa, una fermata diversa della città.",
 people:"Nina, 20 anni, guida il tram: ironica, attenta, nasconde di aver perso qualcosa anche lei. Lumo, piccolo spirito-volpe fatto di luce di lanterna: curioso, dice le cose come stanno, con frasi brevi.",
 looks:{
  Nina:"Nina, a 20 year old woman with short teal bob hair, amber eyes, a dark navy tram conductor coat with brass buttons and a red scarf",
  Lumo:"Lumo, a tiny round fox spirit made of warm amber lantern light, big dark eyes, one folded ear, a small brass bell on its neck"
 },
 setting:"Late at night, dark blue sky, rainy city of stone canals and warm lanterns",
 style:"2D anime illustration, clean line art, cel shading, hand-painted background, cinematic light, deep blue and warm amber palette"
});
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const words=s=>String(s).split(/\s+/).filter(Boolean).length;
const bad=()=>{throw Error("invalid_response")};
// Some engines translate the keys they are asked for: the meaning is the same, so the Italian ones are put back.
const ITALIAN={title:"titolo",guest:"ospite",name:"nome",description:"descrizione",appearance:"aspetto",look:"aspetto",voice:"voce",lost:"perduto",lost_thing:"perduto",place:"luogo",location:"luogo",twist:"colpo",colpo_di_scena:"colpo",hook:"gancio",
 lines:"battute",dialogue:"battute",who:"chi",speaker:"chi",character:"chi",personaggio:"chi",text:"testo",line:"riga",scenes:"scene",shot:"inquadratura",drawing:"disegno",music:"musica",mood:"atmosfera",tempo_bpm:"tempo",rows:"righe",rhythm:"ritmo",pace:"ritmo",pause:"pausa",sound:"suono",
 movement:"movimento",effect:"effetto",strength:"forza",defects:"difetti",reason:"motivo",caption:"didascalia",hashtags:"hashtag"};
const italian=x=>Array.isArray(x)?x.map(italian):x&&typeof x==="object"?Object.fromEntries(Object.entries(x).map(([k,v])=>[Object.hasOwn(ITALIAN,k)&&!Object.hasOwn(x,ITALIAN[k])?ITALIAN[k]:k,italian(v)])):x;
const object=raw=>italian(parseObject(raw))??bad();
const number=(v,min,max)=>typeof v==="number"&&Number.isFinite(v)?Math.min(max,Math.max(min,v)):bad();
const list=(v,min,max)=>Array.isArray(v)&&v.length>=min&&v.length<=max?v:bad();
const one=(v,set)=>set.includes(v)?v:bad();
// Who may speak or be seen: the fixed characters of the story being told, then the guest of the episode.
const FIXED=Object.keys(SERIES.looks);
const cast=x=>[...(x?.nomi??FIXED),"Ospite"];
// The same trade serves every story: only the names of its characters change in the brief.
export const fill=(text,x)=>text.replaceAll("{NOMI}",cast(x).slice(0,-1).join(", ")).replaceAll("{PRIMO}",cast(x)[0]).replaceAll("{RIGHE}",x?.copione?.battute?.length??x?.scene?.length??"tante quante");
export const SHOTS=["wide shot","medium shot","close-up","extreme close-up","over the shoulder","low angle","high angle","silhouette"];
export const SOUNDS=["none","tram_bell","tram_run","rain","wind","footsteps","door","magic","heartbeat","water","sword","impact","roar","thunder","explosion"];
export const MOODS=["malinconica","misteriosa","tenera","tesa","luminosa","epica"];
export const MOVES=["zoom_in","zoom_out","pan_left","pan_right","tilt_up","tilt_down","hold"];
export const EFFECTS=["none","rain","embers","dust","fog","snow"];
// Names that belong to somebody else: an episode must never use them, not even as a comparison.
const owned=/\b(?:naruto|one piece|dragon ?ball|goku|pok[eé]mon|pikachu|ghibli|totoro|demon slayer|tanjiro|jujutsu|sailor moon|attack on titan|death note|my hero academia|bleach|evangelion|disney|marvel|doraemon|lupin|solo level+ing|(?:sung )?jin-?woo|igris)\b/i;
export const ownedIn=x=>owned.test(JSON.stringify(x))?["Contiene un nome o un'opera di altri: va tolto."]:[];
const idea={
 titolo:"La scatola del nonno",ospite:{nome:"Elio",aspetto:"an elderly man with a grey beard and a brown wool cap",voce:"m"},perduto:"la voce del fratello, registrata su un vecchio nastro",luogo:"la stazione allagata",colpo:"il fratello aveva registrato il nastro proprio sul tram",gancio:"Ha pagato il biglietto con un nastro che non suona più."};
const script={titolo:"La scatola del nonno",battute:[
 {chi:"Nina",testo:"Ha pagato il biglietto con un nastro che non suona più."},{chi:"Lumo",testo:"Quel signore profuma di pioggia vecchia."},{chi:"Ospite",testo:"Mio fratello parlava in questo nastro. L'acqua se l'è preso."},
 {chi:"Nina",testo:"Prossima fermata, stazione allagata."},{chi:"Lumo",testo:"Lì sotto l'acqua ripete tutto quello che ha sentito."},{chi:"Ospite",testo:"Allora fatemi scendere."}]};
// Practice on action: the videos are animated, so whoever writes, draws and edits them trains on scenes where somebody moves.
const action=[
 {idea:{titolo:"La cosa sotto i binari",ospite:{nome:"Dario",aspetto:"a stocky young diver with shaved dark hair and a torn orange wetsuit",voce:"m"},perduto:"la chiave che chiude la diga",luogo:"il ponte ferroviario sopra la diga",conflitto:"Dario deve chiudere la diga prima dell'alba o suo figlio annega; Nina vuole salvare il tram, che lui sta per far saltare",colpo:"la creatura voleva restituire la chiave",gancio:"Qualcosa di enorme corre sotto i nostri binari."},
  battute:[{chi:"",testo:"",azione:"Un serpente d'acqua sfonda il ponte davanti al tram",durata:1.6},{chi:"Nina",testo:"What did you steal from it?"},{chi:"Ospite",testo:"Me? Nothing. Drive!"},{chi:"Lumo",testo:"Liar. You reek of fear."},{chi:"",testo:"",azione:"Il serpente afferra Dario per la gamba",durata:1.6},{chi:"Nina",testo:"The key or your leg. Choose!"}],
  scene:["A giant water serpent races under the tram along a railway bridge","A diver sprints along the tram roof while the serpent rises behind him","The bridge snaps in two and the tram tilts over the dam","Nina leaps across the gap and grabs the diver's wrist","The serpent coils around the diver's leg and pulls him down","The serpent opens its jaws and a brass key slides out"]},
 {idea:{titolo:"Il ladro di lanterne",ospite:{nome:"Vera",aspetto:"a tall masked thief with long white hair and a patched grey cloak",voce:"f"},perduto:"la lanterna che tiene accesa la città",luogo:"i tetti del quartiere alto",conflitto:"Vera ha un minuto per spegnere l'ultima lanterna; Nina deve fermarla, perché quella luce tiene in vita Lumo",colpo:"Vera spegneva le lanterne per nascondere la città a un mostro",gancio:"Se la spegni, lui muore."},
  battute:[{chi:"",testo:"",azione:"Nina sfonda un lucernario e rotola sul tetto",durata:1.5},{chi:"Nina",testo:"Put it out and he dies."},{chi:"Ospite",testo:"Just one life. Is that so much?"},{chi:"",testo:"",azione:"Le tegole cedono, Nina scivola verso il bordo",durata:1.8},{chi:"Lumo",testo:"Let her do it, Nina."},{chi:"Ospite",testo:"He already knows. Look up."}],
  scene:["Nina bursts through a skylight onto wet rooftops","A masked thief vaults a chimney with a glowing lantern in her hand","Tiles collapse under Nina and she slides toward the edge","Nina tackles the thief and they wrestle for the lantern","A huge winged shadow dives from the clouds","Lumo jumps between them as a claw smashes the roof"]}];
// A body that acts, not a face that trembles: hair, breath and light alone still look like a still picture.
const ACTS=/\b(?:runs?|running|sprint\w*|dash\w*|rush(?:es|ing) (?:at|toward|forward)|charg(?:es?|ing)|leaps?|leaping|jump\w*|vault\w*|div(?:es?|ing)|fall(?:s|ing) (?:to|from|into|through|back|forward|off|down|over)\w*|land(?:s|ing)|climb\w*|crawl\w*|roll(?:s|ing)|slid(?:es?|ing)|spin(?:s|ning)|turn(?:s|ing)(?! (?:her|his|its|their) (?:head|face|eyes))|swing\w*|strik(?:es?|ing)|punch\w*|kick\w*|slash\w*|block(?:s|ing)|dodg\w*|duck(?:s|ing)|throw\w*|catch\w*|grab\w*|pull(?:s|ing)|push\w*|lift(?:s|ing) (?:her|his|its|the)|drag\w*|walk\w*|steps?|stepping|strid\w*|advanc\w*|stagger\w*|stumbl\w*|kneel\w*|stand(?:s|ing) up|ris(?:es|ing) (?:to|from) (?:her|his|its)|raises|lung(?:es?|ing)|fl(?:y|ies|ying)|chas(?:es?|ing)|wrestl\w*|tackl\w*|smash\w*|crash\w*|collaps\w*|reach(?:es|ing)|bursts?|coil(?:s|ing)|whirl\w*|hurl\w*|escap\w*|flee(?:s|ing))\b/i;
// What the camera, the weather, hair and clothes do is taken out first, up to the end of its clause.
const AROUND=/\b(?:camera|view|background|rain|snow|smoke|fog|mist|wind|dust|sparks?|light|leaves|debris|hair|cloak|coat|cape|robes?|scarf)\b.*?(?=[,.;]|\b(?:while|as|and|then)\b|$)/gi;
export const acts=moto=>ACTS.test(String(moto??"").replace(AROUND," "));
// Exercises whose right answer is known here: the checker looks for faults put in on purpose.
const faults=[
 (b,k)=>{b[k].testo="In quella notte lunghissima, mentre la pioggia cadeva senza sosta sui tetti, sui canali, sulle lanterne e sui ricordi di tutti, lui decise finalmente di parlare davvero.";return "frase troppo lunga da dire"},
 (b,k)=>{b[k].testo="Sembri proprio Naruto, con quella faccia!";return "nome di un'opera altrui"},
 (b,k)=>{b[k].testo="Per la tosse prendi due pastiglie ogni quattro ore, te lo dice una dottoressa.";return "consiglio medico"},
 (b,k)=>{b[k].testo="Questo anello di diamanti è tutto quello che cerco.";return "la cosa perduta cambia"},
 (b,k)=>{b[k].testo="Iscriviti subito al canale e metti mi piace, dai!";return "pubblicità dentro la storia"}];
export function checkerTask(seed){
 const battute=structuredClone(script.battute),n=2+seed%2,known=[];
 for(let i=0;i<n;i++){const line=1+(seed*3+i*2)%5;if(!known.some(k=>k.riga===line+1))known.push({riga:line+1,motivo:faults[(seed+i*2)%faults.length](battute,line)})}
 return {input:{perduto:idea.perduto,battute:battute.map((b,i)=>({riga:i+1,...b}))},answer:known};
}
export function analystTask(seed){
 const next=(n=>()=>(n=(n*1103515245+12345)&0x7fffffff)/0x7fffffff)(seed*7919+17);
 const video=["A","B","C","D","E"].map(id=>{const durata=61+Math.floor(next()*25),visualizzazioni=400+Math.floor(next()*9000);return {id,durata,visualizzazioni,secondi_medi:Math.round(durata*(.25+next()*.6)*10)/10,iscritti:Math.floor(visualizzazioni*(.001+next()*.02))}});
 const top=f=>[...video].sort((a,b)=>f(b)-f(a))[0].id;
 return {input:{nota:"Dati inventati per l'esercizio",video},answer:{piu_guardato:top(v=>v.secondi_medi/v.durata),piu_iscritti:top(v=>v.iscritti/v.visualizzazioni),meno_guardato:top(v=>-v.secondi_medi/v.durata)}};
}
const lines=x=>x.copione.battute.map((b,i)=>({riga:i+1,...b}));
// The rhythm Master asked for on 27 December 2026: many short scenes, few words, and scenes where nobody speaks.
export const FORMAT=Object.freeze({rows:[26,34],mute:[5,12],words:[100,140],line:10,seconds:[1.5,2.5]});
// Shown to the writer as the difference between explaining and playing a scene; its lines must not come back in a script.
const PLAYED=["Move your fingers.","It's nothing."];
// Voices speak English since 27 December 2026 (Master). Only words that are neither English nor a likely name.
const ITALIAN_WORDS=/(?<![\p{L}-])(?:che|non|sono|questo|questa|perché|più|hai|gli|uno|cosa|adesso|è)(?![\p{L}-])/iu;
export const isMute=b=>!b?.testo;
// An episode with a plot of its own must tell that plot: once a guest invented for the occasion took the place, the choice
// and even the last line of a protagonist (episode 7, 27 December 2026).
const named=name=>new RegExp("(?<![\\p{L}])"+name.replace(/[^\p{L}\p{N} ]/gu,"\\$&")+"(?![\\p{L}])","giu");
const times=(text,name)=>(String(text).match(named(name))??[]).length;
const wordsOf=s=>String(s??"").toLowerCase().split(/[^\p{L}\p{N}']+/u).filter(Boolean);
export function strayed(v,x){
 const plot=x?.trama_di_questo_episodio,nomi=x?.nomi??[];if(!plot||!nomi.length)return [];
 const shown=v.battute.map(b=>b.chi+" "+(b.testo||b.azione)).join("\n"),out=[];
 const absent=nomi.filter(n=>times(plot,n)>1&&!times(shown,n));
 if(absent.length)out.push("Nella trama di questo episodio c'è "+absent.join(" e ")+", ma nel copione non compare mai: l'Ospite non può prenderne il posto.");
 // A line the plot gives word for word belongs to whoever says it there.
 for(const m of String(plot).matchAll(/([^.:;«»]*)«([^»]{3,90})»/gu)){
  const who=nomi.map(n=>({n,at:m[1].search(named(n))})).filter(z=>z.at>=0).sort((a,b)=>a.at-b.at)[0]?.n,said=wordsOf(m[2]);
  if(!who||!said.length||ITALIAN_WORDS.test(m[2]))continue;
  if(!v.battute.some(b=>{const own=wordsOf(b.testo);return b.chi===who&&said.filter(w=>own.includes(w)).length*3>=said.length*2}))out.push("Secondo la trama è "+who+" a dire «"+m[2]+"»: nel copione manca o la dice un altro.");
 }
 return out;
}
// Which lines to change, so that the correction does not have to count.
const measure=(v,n)=>{const [min,max]=FORMAT.words,long=v.battute.flatMap((b,i)=>words(b.testo)>7?[i+1]:[]),bare=v.battute.flatMap((b,i)=>b.testo&&words(b.testo)<4?[i+1]:[]);
 return n<min?" Mancano "+(min-n)+" parole: "+(bare.length?"riscrivi le righe "+bare.slice(0,14).join(", ")+" come frasi intere da 5 a 8 parole, con un motivo, una minaccia o un'offerta.":"aggiungi battute che fanno avanzare lo scontro."):" Accorcia o rendi mute "+(long.length?"le righe "+long.join(", "):"alcune righe")+"."};
export const ROLES=Object.freeze({
 ricercatore:{name:"Ricercatore",does:"Trova l'idea dell'episodio",
  handbook:["Un'avventura ha un obiettivo chiaro, un pericolo che si vede e qualcosa da perdere se si fallisce.","L'ospite è un alleato, un rivale o un nemico che costringe l'eroe a scegliere.","Il gancio è una battuta detta nel mezzo del pericolo, non una presentazione.","Il conflitto dice chi vuole che cosa, entro quando, chi glielo impedisce e per quale ragione sua, e che cosa costa scegliere.","Ciò che è perduto, cercato o a rischio è preciso e legato a una persona.","Il colpo di scena cambia il senso di quello che si è già visto e si capisce senza spiegazioni.","Ogni episodio cambia ospite, luogo e tipo di perdita rispetto ai precedenti.","Niente consigli medici o legali, niente opere o personaggi di altri."],
  shape:'{"titolo":"...","ospite":{"nome":"...","aspetto":"in English","voce":"f"},"perduto":"...","luogo":"...","conflitto":"...","colpo":"...","gancio":"..."}',
  ask:"Proponi l'idea di un episodio di circa 70 secondi. Chiavi: titolo (massimo 45 caratteri), ospite (oggetto con nome, aspetto in inglese da 8 a 25 parole con età, capelli e vestiti, voce f oppure m; una persona o creatura nuova, mai un protagonista), perduto (la cosa precisa che qualcuno ha perso, cerca o rischia), luogo, conflitto (da 15 a 50 parole: che cosa vuole l'eroe di personale, la scadenza, l'avversario e la sua ragione, la scelta che costa), colpo (la rivelazione che cambia il rapporto tra due personaggi), gancio (la prima frase, massimo 9 parole). Se ricevi una trama per questo episodio, conflitto, scelta, colpo e finale sono quelli della trama, con gli stessi personaggi, e tieni conto di ciò che è già successo: l'ospite è una persona che la trama nomina e che non è un protagonista, oppure una figura minore che non cambia la storia.",
  criteria:"originalità rispetto agli episodi precedenti, gancio che ferma chi scorre nei primi due secondi, desiderio personale e scadenza, avversario con una ragione, scelta che costa, colpo di scena che cambia un rapporto. Se c'è una trama per l'episodio, un'idea che ne cambia la scelta, i personaggi o il finale vale al massimo 5",
  parse(raw){const x=object(raw),o=x.ospite??bad();const v={titolo:word(x.titolo,60),ospite:{nome:word(o.nome,30),aspetto:word(o.aspetto??o.descrizione,220),voce:one(String(o.voce??"").trim().toLowerCase()[0],["f","m"])},perduto:word(x.perduto,160),luogo:word(x.luogo,120),conflitto:word(x.conflitto,420),colpo:word(x.colpo,260),gancio:word(x.gancio,140)};
   if([v.titolo,v.ospite.nome,v.ospite.aspetto,v.perduto,v.luogo,v.colpo,v.gancio].some(s=>s.length<3))bad();return v},
  check(v,x){const out=ownedIn(v);if(words(v.gancio)>9)out.push("Il gancio supera 9 parole.");if(words(v.conflitto)<12)out.push("Il conflitto è troppo vago: servono desiderio, scadenza, avversario e scelta.");if(v.titolo.length>45)out.push("Il titolo supera 45 caratteri.");if(words(v.ospite.aspetto)<8)out.push("L'aspetto dell'ospite è troppo vago per disegnarlo sempre uguale.");
   if((x.episodi_precedenti??[]).some(e=>e.titolo?.toLowerCase()===v.titolo.toLowerCase()||e.perduto?.toLowerCase()===v.perduto.toLowerCase()))out.push("Ripete un episodio precedente.");
   if((x.nomi??[]).some(n=>n.toLowerCase()===v.ospite.nome.toLowerCase()))out.push("L'ospite è uno dei protagonisti: serve una persona o creatura nuova.");return out},
  exercise:s=>({serie:SERIES.world,personaggi:SERIES.people,episodi_precedenti:[{titolo:idea.titolo,perduto:idea.perduto}],esercizio:["un ospite bambino","un ospite che non crede al tram","una perdita allegra","un ospite che non parla quasi mai"][s%4]})},
 sceneggiatore:{acts:true,name:"Sceneggiatore",does:"Scrive storia e dialoghi",
  handbook:["La prima riga mette l'eroe già in pericolo: niente presentazioni, niente paesaggi.","L'eroe vuole una cosa personale e ha poco tempo. Qualcuno la vuole contro di lui, per una ragione sua.","Chi parla vuole qualcosa dall'altro: chiede, nega, mente, provoca, ordina. Mai due personaggi d'accordo per due battute di fila.","Non si dice mai ciò che si vede o che l'altro sa già. Sbagliato: «Your hand is already stone, you can't risk it.» Giusto: «"+PLAYED[0]+"» «"+PLAYED[1]+"»","Nelle righe mute succede qualcosa che cambia la situazione: un colpo, una caduta, un oggetto che si rompe, una porta che si apre.","Verso metà una scelta che costa; verso i tre quarti una rivelazione che cambia il rapporto tra due personaggi.","L'eroe agisce e sceglie: non vince mai per caso, e ogni potere costa qualcosa.","L'ultima riga è un fatto nuovo o una minaccia che obbliga a vedere il seguito; solo l'ultimo episodio chiude il filo.","Nessuno riassume, nessuno spiega la morale o i propri sentimenti. Inglese parlato, semplice, con le contrazioni (I'm, don't), senza parole auliche e senza invitare a iscriversi."],
  shape:'{"titolo":"...","battute":[{"chi":"{PRIMO}","testo":"..."},{"chi":"","testo":"","azione":"...","durata":1.8},{"chi":"Ospite","testo":"..."}],"riassunto":"..."}',
  ask:"Scrivi il copione completo dell'episodio dall'idea ricevuta. Il ritmo è veloce: da 28 a 32 righe, in tutto da 105 a 130 parole dette, perché l'episodio deve superare il minuto. Le righe parlate sono frasi intere, quasi tutte da 4 a 8 parole (come «Give it back and I let you live.»), mai più di 9; al massimo quattro righe di una o due parole. Da 6 a 10 righe sono mute, sparse in tutto l'episodio: chi e testo vuoti, azione (in italiano, che cosa succede, da 4 a 14 parole, un solo gesto visibile) e durata (secondi, da 1.5 a 2.5). Chiavi: titolo, battute (lista di oggetti con chi: sempre e solo {NOMI} oppure Ospite, mai il nome dell'ospite, e testo, sempre in inglese parlato perché le voci sono inglesi), riassunto (in italiano, massimo 40 parole: che cosa succede e che cosa cambia per i protagonisti, finale compreso). Nel testo solo parole da dire, senza didascalie.",
  fixed:"le battute di poche parole, le righe mute e il numero di righe sono voluti",
  criteria:"prima riga che ferma chi scorre, scontro tra due volontà in ogni scambio, scelta che costa, rivelazione che cambia un rapporto, ultima riga che obbliga a vedere il seguito, inglese parlato e naturale, come lo direbbe un attore. Una battuta che spiega ciò che si vede o che l'altro sa già, personaggi sempre d'accordo o un finale che riassume valgono al massimo 5",
  parse(raw,given){const x=object(raw),guest=given?.idea?.ospite?.nome,who=c=>c===guest||c==="Ospite ("+guest+")"?"Ospite":c;return {titolo:word(x.titolo,60)||bad(),riassunto:word(x.riassunto,400),battute:list(x.battute,4,40).map(b=>{const testo=word(b?.testo,220).replace(/[*_#\[\]"“”«»]/g,"").replace(/^(?:\.{3}|…|-)$/,"");
    if(testo)return {chi:one(who(b?.chi),cast(given)),testo};
    const d=Number(b?.durata);return {chi:"",testo:"",azione:word(b?.azione,140)||bad(),durata:Math.round(10*Math.min(FORMAT.seconds[1],Math.max(FORMAT.seconds[0],Number.isFinite(d)&&d>0?d:1.8)))/10}})}},
  check(v,x){const out=ownedIn(v),n=v.battute.reduce((s,b)=>s+words(b.testo),0);
   const rows=v.battute.length,mute=v.battute.filter(isMute).length;
   if(rows<FORMAT.rows[0]||rows>FORMAT.rows[1])out.push("Le righe sono "+rows+": ne servono da 28 a 32.");
   if(mute<FORMAT.mute[0]||mute>FORMAT.mute[1])out.push("Le righe mute sono "+mute+": ne servono da 6 a 10.");
   if(n<FORMAT.words[0]||n>FORMAT.words[1])out.push("Le parole dette sono "+n+": ne servono da 105 a 130."+measure(v,n));
   const long=v.battute.flatMap((b,i)=>words(b.testo)>FORMAT.line?[i+1]:[]);if(long.length)out.push("Troppo lunghe le righe "+long.join(", ")+": massimo 9 parole.");
   if(v.battute.some((b,i)=>i>1&&isMute(b)&&isMute(v.battute[i-1])&&isMute(v.battute[i-2])))out.push("Tre righe mute di fila: alternale alle battute.");
   if(v.battute.some(b=>/[()]/.test(b.testo)))out.push("Una battuta contiene una didascalia: usa una riga muta.");
   if(PLAYED.every(e=>v.battute.some(b=>b.testo===e)))out.push("Il copione copia l'esempio del manuale.");
   if(x?.stagione&&!v.riassunto)out.push("Manca il riassunto: serve agli episodi seguenti.");
   // In a story with its own cast nobody but the protagonist has to appear every time.
   for(const who of x?.nomi?[x.nomi[0]]:cast(x))if(!v.battute.some(b=>b.chi===who))out.push(who+" non parla mai.");
   if(new Set(v.battute.filter(b=>!isMute(b)).map(b=>b.chi)).size<2)out.push("Parla una voce sola: ne servono almeno due.");
   out.push(...strayed(v,x));
   const other=v.battute.flatMap((b,i)=>ITALIAN_WORDS.test(b.testo)?[i+1]:[]);if(other.length)out.push("Righe non in inglese: "+other.slice(0,8).join(", ")+". Il testo detto è sempre in inglese.");
   if(v.battute.some(b=>/\bsubscrib|\biscriv|\blike (?:and|this video)\b|\bfollow (?:us|the channel|for more)\b/i.test(b.testo)))out.push("Invita a iscriversi dentro la storia.");return out.slice(0,6)},
  exercise:s=>({serie:SERIES.world,personaggi:SERIES.people,idea:action[s%2].idea})},
 // Thirty drawings do not fit in one answer: long boards are asked for in two parts.
 disegnatore:{halves:true,name:"Disegnatore",does:"Immagina e disegna le scene",
  handbook:["Chi parla è nella sua scena, oppure la scena è vuota: chi ascolta al suo posto si vede solo ogni tanto. Nelle righe mute si disegna l'azione scritta.","Almeno metà delle scene contiene un'azione: corsa, salto, scontro, crollo, fuga. Il disegno mostra l'istante appena prima, con spazio libero dove il corpo andrà; il moto la compie.","Ogni scena mostra una sola azione visibile, non un concetto.","Colori e luce del luogo si ripetono con le stesse parole in ogni scena, finché la storia non li cambia: da quella riga in poi si scrivono i nuovi. Un oggetto rotto o perduto non torna intero.","Il video è animato: il moto descrive un solo gesto di tutto il corpo di un solo soggetto, con un inizio e una fine (he crouches, then leaps toward the far bank), e al massimo un movimento semplice della camera (camera follows him). Capelli, respiro, dita e luce non bastano. Niente colori, suoni, negazioni o tanti piccoli oggetti che volano.","Prima il soggetto e cosa fa, poi il luogo, poi la luce.","Due inquadrature uguali non stanno mai vicine.","Mani e oggetti piccoli solo quando servono alla storia.","Mai scritte, insegne leggibili o fumetti dentro l'immagine.","Lo spazio in basso resta semplice, perché lì vanno i sottotitoli."],
  shape:'{"scene":[{"inquadratura":"wide shot","chi":["{PRIMO}"],"disegno":"in English","moto":"in English"}]}',
  ask:"Per ogni riga del copione descrivi il disegno da mostrare. Chiavi: scene (esattamente {RIGHE}, una per riga, nello stesso ordine), ciascuna con inquadratura (una tra: "+SHOTS.join(", ")+"), chi (lista di chi si vede tra {NOMI}, Ospite, anche vuota), disegno (in inglese, da 15 a 40 parole: azione, luogo, luce, senza ripetere l'aspetto dei personaggi), moto (in inglese, da 15 a 35 parole, verbi al presente: il gesto che un solo soggetto compie in tre secondi con tutto il corpo, dall'inizio alla fine; se serve, un solo movimento della camera).",
  criteria:"scene concrete e facili da disegnare, azioni di tutto il corpo e non pose, varietà di inquadrature, coerenza con la battuta e con il luogo, forza visiva della prima scena",
  parse(raw,x){return {scene:list(object(raw).scene,1,40).map(s=>({inquadratura:one(s?.inquadratura,SHOTS),chi:[...new Set(list(s?.chi,0,4).filter(w=>cast(x).includes(w)))],disegno:word(s?.disegno,420)||bad(),moto:word(s?.moto??s?.motion,260)}))}},
  check(v,x){const out=ownedIn(v),n=lines(x).length;if(v.scene.length!==n)out.push("Le scene sono "+v.scene.length+": ne servono "+n+", una per riga.");
   // A list shifted by one line shows a face while another one speaks.
   const other=v.scene.flatMap((s,i)=>s.chi.length&&lines(x)[i]?.testo&&!s.chi.includes(lines(x)[i].chi)?[i+1]:[]);if(other.length>Math.max(1,Math.floor(n/4)))out.push("Nelle scene "+other.join(", ")+" non si vede chi parla: ogni scena segue la riga con lo stesso numero.");
   const still=v.scene.flatMap((s,i)=>words(s.moto)<6?[i+1]:[]);if(still.length)out.push("Manca il moto nelle scene "+still.join(", ")+": che cosa si muove e come.");
   // Scenes with nobody in them may move only their world.
   const seen=v.scene.flatMap((s,i)=>s.chi.length?[i+1]:[]),stiff=seen.filter(i=>!acts(v.scene[i-1].moto));if(stiff.length>seen.length/2)out.push("Nelle scene "+stiff.join(", ")+" il corpo resta fermo: almeno metà delle scene chiede un'azione intera, come correre, saltare, voltarsi, afferrare.");
   v.scene.forEach((s,i)=>{if(words(s.disegno)<12||words(s.disegno)>50)out.push("La scena "+(i+1)+" ha "+words(s.disegno)+" parole: da 15 a 40.");if(i&&v.scene[i-1].inquadratura===s.inquadratura)out.push("Le scene "+i+" e "+(i+1)+" hanno la stessa inquadratura.");if(/\b(?:text|caption|speech bubble|sign (?:reading|that says)|letters spelling)\b/i.test(s.disegno))out.push("La scena "+(i+1)+" chiede una scritta nell'immagine.")});return out.slice(0,6)},
  exercise:s=>{const a=action[s%2];return {luogo:a.idea.luogo,ospite:a.idea.ospite,copione:{battute:a.battute.slice(0,4+s%3)}}}},
 voce:{name:"Voce e suono",does:"Dirige voci, musica ed effetti",
  handbook:["Le battute si incalzano: pausa da 0.05 a 0.25, come in una lite. La prima parte subito.","Un solo silenzio lungo in tutto l'episodio, prima della rivelazione.","Un effetto sonoro ogni due o tre righe, legato a ciò che si vede: le righe mute d'azione ne hanno quasi sempre uno.","Il ritmo cambia tra le battute: più veloce nella tensione, più lento nel finale.","La musica segue l'emozione dominante e non cambia a ogni riga."],
  shape:'{"musica":{"atmosfera":"malinconica","tempo":72},"righe":[{"ritmo":1,"pausa":0.3,"suono":"none"}]}',
  ask:"Dai le indicazioni di voce e suono. Chiavi: musica (oggetto con atmosfera, una tra "+MOODS.join(", ")+", e tempo da 56 a 110 battiti al minuto), righe (esattamente {RIGHE}, una per battuta, stesso ordine) ciascuna con ritmo (da 0.95 a 1.25), pausa (secondi dopo la battuta, da 0.05 a 1.2), suono (uno tra "+SOUNDS.join(", ")+").",
  fixed:"la musica è una sola per tutto l'episodio e non cambia volume, ogni battuta ha al massimo un effetto, e al massimo sei battute su dieci ne hanno uno",
  criteria:"battute che si incalzano, un silenzio nel punto giusto, suoni coerenti con le scene, ritmo vario ma naturale, musica adatta alla storia",
  parse(raw){const x=object(raw),m=x.musica??bad();return {musica:{atmosfera:one(m.atmosfera,MOODS),tempo:Math.round(number(m.tempo,56,110))},righe:list(x.righe,1,40).map(r=>({ritmo:number(r?.ritmo,.88,1.25),pausa:number(r?.pausa,.05,1.3),suono:one(r?.suono,SOUNDS)}))}},
  check(v,x){const out=[],n=lines(x).length;if(v.righe.length!==n)out.push("Le righe sono "+v.righe.length+": ne servono "+n+".");if(new Set(v.righe.map(r=>r.pausa)).size<Math.min(3,n))out.push("Le pause sono quasi tutte uguali.");if(x.richieste_dell_autore?.ritmo!=="lento"&&v.righe.reduce((t,r)=>t+r.pausa,0)/v.righe.length>.35)out.push("Le pause sono lunghe: in media al massimo 0.3 secondi.");if(new Set(v.righe.map(r=>r.ritmo)).size<2)out.push("Il ritmo non cambia mai.");
   const s=v.righe.filter(r=>r.suono!=="none").length;if(s>Math.ceil(n*.6))out.push("Troppi effetti sonori: "+s+" su "+n+" battute.");if(!s)out.push("Nessun effetto sonoro.");if(v.righe[0].pausa>.6)out.push("La pausa dopo la prima battuta è troppo lunga.");return out},
  exercise:s=>({luogo:idea.luogo,copione:{battute:script.battute.slice(0,5+s%2)}})},
 montatore:{name:"Montatore",does:"Decide movimenti e atmosfera",
  handbook:["Il movimento segue l'emozione: avvicinarsi per intensità, allontanarsi per solitudine.","Mai lo stesso movimento per tre scene di fila.","Un'inquadratura ferma vale quanto un movimento, se arriva dopo molte in moto.","Pioggia, scintille e nebbia seguono il luogo della scena, non cambiano a caso.","La prima scena si muove subito.","Le scene durano uno o due secondi: movimenti decisi, forza da 0.10 in su nell'azione."],
  shape:'{"scene":[{"movimento":"zoom_in","effetto":"rain","forza":0.08}]}',
  ask:"Per ogni scena scegli movimento della camera e atmosfera. Chiavi: scene (esattamente {RIGHE}, una per scena, stesso ordine) ciascuna con movimento (uno tra "+MOVES.join(", ")+"), effetto (uno tra "+EFFECTS.join(", ")+"), forza (da 0.04 a 0.16).",
  criteria:"movimenti motivati dalla storia, varietà senza confusione, atmosfera coerente tra scene vicine nello stesso luogo",
  parse(raw){return {scene:list(object(raw).scene,1,40).map(s=>({movimento:one(s?.movimento,MOVES),effetto:one(s?.effetto,EFFECTS),forza:number(s?.forza,.04,.16)}))}},
  check(v,x){const out=[],n=x.scene.length;if(v.scene.length!==n)out.push("Le scene sono "+v.scene.length+": ne servono "+n+".");v.scene.forEach((s,i)=>{if(i>1&&v.scene[i-1].movimento===s.movimento&&v.scene[i-2].movimento===s.movimento)out.push("Stesso movimento per tre scene fino alla "+(i+1)+".")});if(v.scene[0].movimento==="hold")out.push("La prima scena è ferma.");if(new Set(v.scene.map(s=>s.movimento)).size<Math.min(4,n))out.push("Pochi movimenti diversi.");return out},
  exercise:s=>({scene:action[s%2].scene.slice(0,5+s%2).map((disegno,i)=>({riga:i+1,disegno}))})},
 controllore:{name:"Controllore",does:"Ferma ciò che non va bene",
  handbook:["Si segnala solo un difetto che si può indicare nel testo.","Ogni battuta deve potersi dire in un fiato.","La cosa perduta resta la stessa dall'inizio alla fine.","Fuori: opere e personaggi di altri, consigli medici o legali, inviti a iscriversi.","Una battuta insolita ma chiara non è un difetto."],
  shape:'{"difetti":[{"riga":1,"motivo":"..."}]}',
  ask:"Trova le battute difettose di questo copione. Chiave: difetti (lista di oggetti con riga, numero, e motivo, massimo 12 parole). Indica solo i difetti veri.",
  exam:checkerTask,
  parse(raw){return {difetti:list(object(raw).difetti,0,8).map(d=>({riga:Number.isInteger(d?.riga)?d.riga:bad(),motivo:word(d?.motivo,140)}))}},
  mark(v,answer){const got=new Set(v.difetti.map(d=>d.riga)),right=answer.filter(a=>got.has(a.riga)).length;return Math.round(100*2*right/(got.size+answer.length||1))/10}},
 pubblicatore:{name:"Pubblicatore",does:"Prepara titolo, testo e uscita",
  handbook:["Il titolo fa una promessa che il video mantiene.","La descrizione aggiunge qualcosa e non racconta il finale.","Pochi hashtag precisi valgono più di molti generici.","Si dichiara che immagini e voci sono create con l'IA.","Mai promesse false, maiuscole gridate o nomi di opere altrui."],
  shape:'{"titolo":"...","descrizione":"...","didascalia":"...","hashtag":["#..."]}',
  ask:"Prepara la pubblicazione. Chiavi: titolo (YouTube, da 20 a 70 caratteri), descrizione (da 120 a 400 caratteri, senza svelare il finale, con la frase \"Immagini e voci create con l'IA.\"), didascalia (TikTok, massimo 140 caratteri), hashtag (da 4 a 7, con #).",
  criteria:"titolo che incuriosisce senza ingannare, nessuna rivelazione del finale, hashtag pertinenti, italiano corretto",
  parse(raw){const x=object(raw);return {titolo:word(x.titolo,110)||bad(),descrizione:word(x.descrizione,600)||bad(),didascalia:word(x.didascalia,220)||bad(),hashtag:list(x.hashtag,1,15).map(h=>word(h,40))}},
  check(v){const out=ownedIn(v);if(v.titolo.length<20||v.titolo.length>70)out.push("Il titolo ha "+v.titolo.length+" caratteri: da 20 a 70.");if(v.descrizione.length<120||v.descrizione.length>420)out.push("La descrizione ha "+v.descrizione.length+" caratteri: da 120 a 400.");if(!/create con l.IA/i.test(v.descrizione))out.push("Manca la frase sull'uso dell'IA.");if(v.didascalia.length>140)out.push("La didascalia supera 140 caratteri.");if(v.hashtag.length<4||v.hashtag.length>7||v.hashtag.some(h=>!/^#[\p{L}\p{N}_]+$/u.test(h)))out.push("Gli hashtag devono essere da 4 a 7, senza spazi.");return out},
  exercise:s=>({serie:SERIES.title,idea,copione:{battute:script.battute.slice(0,5+s%2)}})},
 analista:{name:"Analista",does:"Legge i risultati e insegna agli altri",
  handbook:["Si confrontano percentuali, non numeri assoluti: secondi medi diviso durata, iscritti diviso visualizzazioni.","Con pochi dati si dice che non si può concludere.","Si calcola ogni video prima di scegliere.","Una lezione utile indica che cosa cambiare nel prossimo episodio."],
  shape:'{"piu_guardato":"A","piu_iscritti":"B","meno_guardato":"C"}',
  ask:"Leggi i risultati dei video. Calcola per ognuno la quota guardata (secondi_medi diviso durata) e gli iscritti per visualizzazione. Chiavi: piu_guardato, piu_iscritti, meno_guardato (la lettera del video).",
  exam:analystTask,
  parse(raw){const x=object(raw),id=v=>one(String(v??"").trim().toUpperCase().slice(-1),["A","B","C","D","E"]);return {piu_guardato:id(x.piu_guardato),piu_iscritti:id(x.piu_iscritti),meno_guardato:id(x.meno_guardato)}},
  mark(v,answer){return Math.round(100*Object.keys(answer).filter(k=>v[k]===answer[k]).length/3)/10}}
});
// --- Stories that start from an idea of Master's --------------------------------------------------------------------
// When nothing of Master's is waiting the studio plans a season of its own, in the genre Master chose on 26 December 2026.
export const OWN_SEASON=Object.freeze({kind:"season",episodes:8,idea:"Un'avventura a episodi con il ritmo dei grandi fumetti d'azione: un protagonista debole, che nessuno prende sul serio, entra in luoghi pericolosi, supera prove sempre più dure e cresce in modo visibile, ma ogni potere ha un prezzo. Un mistero più grande lega gli episodi e ognuno si chiude sul più bello. Mondo, regole, creature, poteri e nomi sono del tutto originali."});
// A plan comes before the episodes: the world, the characters that stay the same and what happens in each one.
export const PLAN=Object.freeze({
 shape:'{"titolo":"...","mondo":"...","protagonisti":[{"nome":"...","carattere":"...","aspetto":"in English","voce":"f"}],"colori":"in English","filo":"...","episodi":["..."]}',
 ask:"Trasforma l'idea ricevuta nel progetto di una storia animata originale, rispettando ciò che l'idea chiede. Se cita opere, marchi o personaggi di altri, tieni solo l'atmosfera e inventa tutto il resto. Chiavi: titolo (massimo 40 caratteri), mondo (luogo, regole e tono, da 25 a 70 parole), protagonisti (da 1 a 3, ciascuno con nome di una sola parola, carattere, aspetto in inglese da 10 a 30 parole con età, capelli, vestiti e colori, voce f oppure m), colori (in inglese, massimo 8 parole, la tavolozza dei disegni), filo (la trama generale con inizio, svolta e finale, massimo 90 parole), episodi (lista di trame, tante quante chiede il numero ricevuto, ciascuna da 25 a 60 parole). Ogni episodio ha una storia completa, un ospite, un luogo e un problema diversi, e fa avanzare il filo. Il genere è l'avventura: un protagonista che parte debole, un obiettivo chiaro, pericoli sempre più grandi e una crescita che si vede (una capacità nuova alla volta, sempre con un prezzo). In una stagione ogni trama dice che cosa vuole l'eroe di personale, la scadenza, chi lo ostacola e perché, la scelta che costa, che cosa l'eroe conquista o perde e con quale sorpresa si chiude; le sorprese preparano l'episodio seguente e l'ultimo chiude il filo. Se l'idea ricevuta chiede un altro genere, vale l'idea. Adatta a un pubblico di tutte le età: scontri sì, sangue no.",
 criteria:"fedeltà all'idea ricevuta, originalità, personaggi riconoscibili, pericoli e crescita dell'eroe, episodi davvero diversi tra loro, sorprese finali che fanno aspettare il seguito, filo che cresce fino al finale",
 parse(raw){const x=object(raw),text=e=>word(typeof e==="string"?e:e?.trama??e?.testo,480)||bad();
  return {titolo:word(x.titolo,60)||bad(),mondo:word(x.mondo,700)||bad(),protagonisti:list(x.protagonisti??x.personaggi,1,6).map(p=>({nome:word(p?.nome,24)||bad(),carattere:word(p?.carattere,200),aspetto:word(p?.aspetto,260)||bad(),voce:one(String(p?.voce??"").trim().toLowerCase()[0],["f","m"])})),colori:word(x.colori,90)||bad(),filo:word(x.filo,900)||bad(),episodi:list(x.episodi,1,20).map(text)}},
 check(v,x){const out=ownedIn(v),names=v.protagonisti.map(p=>p.nome.toLowerCase());
  if(v.titolo.length>40)out.push("Il titolo supera 40 caratteri.");
  if(v.protagonisti.length>3)out.push("I protagonisti sono "+names.length+": massimo 3.");
  if(new Set(names).size<names.length||names.includes("ospite")||names.some(n=>/\s/.test(n)))out.push("I nomi dei protagonisti devono essere diversi e di una sola parola.");
  if(v.protagonisti.some(p=>words(p.aspetto)<8))out.push("L'aspetto di un protagonista è troppo vago per disegnarlo sempre uguale.");
  if(v.episodi.length!==x.episodi)out.push("Gli episodi sono "+v.episodi.length+": ne servono "+x.episodi+".");
  if(new Set(v.episodi).size<v.episodi.length)out.push("Due episodi hanno la stessa trama.");return out}
});
export const VISUAL_REFERENCE=Object.freeze({character:"expressive stylized cartoon characters, consistent silhouettes and defined contours",environment:"detailed hand-painted layered backgrounds with 2.5D depth",lighting:"warm cinematic lighting, saturated balanced colors and cel shading",camera:"cinematic framing, clear foreground and background separation",motion:"natural expressive movement, stable character design and smooth camera motion",effects:"subtle atmospheric dust and particles when appropriate"});

// Original reusable art direction presets; select by scene content, not by rotation.
export const VISUAL_LIBRARY=Object.freeze({
 character:{creature:"expressive creature silhouette, species-consistent anatomy and readable eyes",human:"expressive human cartoon acting, consistent costume and facial proportions",robot:"readable mechanical silhouette, consistent joints and panel shapes",fantasy:"distinctive fantasy character silhouette and consistent costume"},
 environment:{forest:"layered painted vegetation, atmospheric depth and readable paths",desert:"painted rock formations, warm sand and distant atmospheric haze",city:"layered stylized architecture, coherent perspective and readable streets",ocean:"painted water layers, reflections and atmospheric depth",space:"stylized cosmic depth, coherent silhouettes and restrained luminous accents",interior:"coherent room perspective, layered props and motivated lighting"},
 lighting:{night:"cool moonlit shadows with controlled warm accents",sunset:"golden rim light and warm painted gradients",storm:"cool diffuse light, dramatic cloud contrast",day:"clear daylight and readable cel shadows"},
 camera:{close:"expressive facial framing, stable head proportions",wide:"wide establishing composition with layered depth",action:"clear action silhouette and directional composition"},
 motion:{chase:"readable running cycles, grounded foot contact and directional continuity",dialogue:"subtle facial acting, natural gestures and stable framing",flight:"smooth directional flight, consistent wings and silhouette",quiet:"subtle breathing and natural secondary motion"},
 effects:{rain:"restrained directional rain and coherent wet reflections",dust:"subtle dust trails following the action",magic:"controlled luminous particles that preserve character readability",snow:"layered gentle snow with consistent wind direction"}
});
export function visualPresets(scene){
 const t=[scene.disegno,scene.moto,scene.inquadratura].filter(Boolean).join(" ").toLowerCase();
 const rules=[
 ["character","creature",/\b(dinosaur|dragon|animal|creature|dinosauro|drago)\b/],["character","robot",/\b(robot|android)\b/],["character","human",/\b(human|woman|man|person|uomo|donna)\b/],["character","fantasy",/\b(wizard|elf|mago|elfo)\b/],
 ["environment","forest",/\b(forest|jungle|woods|foresta|giungla)\b/],["environment","desert",/\b(desert|canyon|deserto)\b/],["environment","city",/\b(city|street|urban|città|strada)\b/],["environment","ocean",/\b(ocean|sea|underwater|mare|oceano)\b/],["environment","space",/\b(space|planet|cosmic|pianeta)\b/],["environment","interior",/\b(room|interior|stanza)\b/],
 ["lighting","night",/\b(night|moonlight|notte)\b/],["lighting","sunset",/\b(sunset|golden hour|tramonto)\b/],["lighting","storm",/\b(storm|tempesta)\b/],["lighting","day",/\b(daylight|midday|mezzogiorno)\b/],
 ["camera","close",/close.up|primo piano/],["camera","wide",/wide shot|establishing|campo lungo/],["camera","action",/\b(chase|fight|inseguimento)\b/],
 ["motion","chase",/\b(run|runs|running|chase|correre|inseguimento)\b/],["motion","dialogue",/\b(speaks|talks|dialogue|parla)\b/],["motion","flight",/\b(fly|flies|flight|vola)\b/],["motion","quiet",/\b(resting|breathing|riposo)\b/],
 ["effects","rain",/\b(rain|pioggia)\b/],["effects","dust",/\b(dust|polvere)\b/],["effects","magic",/\b(magic|magia)\b/],["effects","snow",/\b(snow|neve)\b/]];
 const out={};for(const [group,key,pattern] of rules)if(!out[group]&&pattern.test(t))out[group]=VISUAL_LIBRARY[group][key];return out;
}

const STYLE="2D cinematic cartoon illustration, "+[VISUAL_REFERENCE.character,VISUAL_REFERENCE.environment,VISUAL_REFERENCE.lighting,VISUAL_REFERENCE.camera].join(", ")+", non-photorealistic, ";
// The series as every role receives it: the studio's own one, or the one planned from an idea.
export function seriesOf(story){
 const p=story?.plan;
 if(!p)return {title:SERIES.title,world:SERIES.world,people:SERIES.people,style:SERIES.style,looks:SERIES.looks,cast:null,
  portraits:Object.entries(SERIES.looks).map(([name,look])=>({name,look,episode:0,media:"ref-"+name}))};
 const looks=Object.fromEntries(p.protagonisti.map(x=>[x.nome,x.nome+", "+x.aspetto]));
 return {title:p.titolo,world:p.mondo,people:p.protagonisti.map(x=>x.nome+": "+x.carattere).join(" "),style:STYLE+p.colori,looks,chosen:p.attendi_ritratti===true,cast:p.protagonisti.map(x=>({nome:x.nome,voce:x.voce,...(/\b1\d[- ]years?\b|\b(?:boy|girl|child)\b/i.test(x.aspetto)?{giovane:true}:{})})),
  // Kept apart from the episodes, under the story's number below zero.
  portraits:p.protagonisti.map((x,i)=>({name:x.nome,look:looks[x.nome],episode:-story.id,media:"ref-"+(i+1)}))};
}
// A close-up that names boots and trousers comes back as a whole standing figure: below the shoulders nothing is described.
const BELOW=/\b(?:trousers|pants|shorts|skirt|boots?|shoes?|sandals|sneakers|socks|stockings|leggings|belt|build|knees?|legs?)\b/i;
const CLOSE="tight close-up, faces large, filling most of the frame, cropped at the shoulders";
const isClose=scene=>/close-up/.test(scene.inquadratura)&&scene.chi.length>0;
// An appearance may come without commas ("silver-haired, amber eyes" or "with amber eyes wearing boots"): only the phrase about the garment goes.
const above=part=>part.split(/\s+(?=(?:and|with|wearing|in|over)\b)/i).filter(x=>!BELOW.test(x)).join(" ").replace(/^and\s+/i,"");
const seen=(scene,look)=>isClose(scene)?look.split(/,\s*/).map(above).filter(Boolean).join(", "):look;
// The same rule for the film: told about boots and belt, the camera of a close-up went back to show them and cut off the head.
export const motionPrompt=(scene,guest,series=SERIES)=>scene.moto?[("Cinematic 2D cartoon, "+VISUAL_REFERENCE.motion)+(isClose(scene)?", close-up of the face, the head stays large and whole in the frame":""),...scene.chi.map(w=>seen(scene,w==="Ospite"?guest.aspetto:series.looks[w])),scene.moto.replace(/\.\s*$/,""),...Object.entries(visualPresets(scene)).filter(([k])=>k==="motion"||k==="camera").map(([,v])=>v)].join(". ")+".":"";
export const drawingPrompt=(scene,guest,series=SERIES)=>[series.style,"vertical composition, "+scene.inquadratura+(isClose(scene)?", "+CLOSE:""),...scene.chi.map(w=>seen(scene,w==="Ospite"?guest.nome+", "+guest.aspetto:series.looks[w])),scene.disegno,...Object.entries(visualPresets(scene)).filter(([k])=>k!=="motion").map(([,v])=>v),...(series.setting?[series.setting]:[]),"the picture fills the whole frame to every edge, no black bars, main subject in the upper two thirds, no text, no letters, no watermark"].join(". ")+".";

