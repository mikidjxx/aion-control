// Generatore automatico metadata pubblicazione: dalle foto YouTube/TikTok di Mirko.
// Titolo, descrizione, hashtag, miniatura/copertina, playlist, pubblico COPPA,
// dichiarazione IA, visibilità, programmazione, commento fissato. Nome tmp mai fuori.
const TMP=/^(tmp|temp|video|file|upload|untitled|senza titolo)[a-z0-9_-]*$/i;
export const isTmpName=s=>{const t=String(s||"").trim().replace(/\.[a-z0-9]+$/i,"");
 return !t||TMP.test(t)||/^[a-f0-9]{16,}$/i.test(t)||/^tmp[a-z0-9]+$/i.test(t)};
const TOPICS=[
 [/coniglio|bunny|rabbit|castello|castle/i,{title:"The Bunny Who Found the Secret Castle",hook:"He was not supposed to open that door…",cover:"SECRET CASTLE?!",tags:["bunny","cuteanimals","fantasy","castle"],playlist:"AION Shorts · Cute Adventures",thumbAt:0.35}],
 [/dinosa|tricerat|vulcano|volcano|lava/i,{title:"Dino Race in the Volcano: Who Wins?",hook:"One jump over lava changes everything…",cover:"LAVA RACE!",tags:["dinosaur","dinorace","volcano","triceratops"],playlist:"AION Shorts · Dino Races",thumbAt:0.55}],
 [/astronaut|pianeta|planet|orbit|teleport/i,{title:"The Astronaut Teleported to the Wrong Planet",hook:"Every planet is stranger than the last…",cover:"WRONG PLANET!",tags:["astronaut","space","planet","scifi"],playlist:"AION ORBIT",thumbAt:0.45}],
 [/criceto|hamster/i,{title:"The Hamster Did the Impossible",hook:"Nobody believed in the tiny hero…",cover:"TINY HERO!",tags:["hamster","cuteanimals","tinyhero"],playlist:"AION Shorts · Hamster Hero",thumbAt:0.6}],
 [/gara|race|racing|kart/i,{title:"The Craziest Photo Finish Ever",hook:"Wait for the last second…",cover:"PHOTO FINISH!",tags:["racing","race","photofinish"],playlist:"AION Shorts · Crazy Races",thumbAt:0.8}],
 [/mostro|monster|robot|arena/i,{title:"Monster vs Robot: The Pilot Reveal",hook:"Wait until the chest opens…",cover:"WHO'S INSIDE?!",tags:["monster","robot","arena"],playlist:"AION Arena",thumbAt:0.65}],
 [/cavernicol|caveman|bufalo|buffalo|gorilla/i,{title:"Who Eats Tonight? Cavemen vs Gorilla",hook:"The hunt goes completely wrong…",cover:"WHO EATS TONIGHT?",tags:["caveman","gorilla","buffalo"],playlist:"WHO EATS TONIGHT?",thumbAt:0.5}]];
const BASE=["shorts","cartoon","animation","aianimation","aionstudio","fyp","viralshorts"];
const PLANETS=[[/calamit|magnet/i,"Magnet Planet"],[/ombrell|umbrella/i,"Umbrella Planet"],[/ascensor|elevator/i,"Elevator Planet"],[/ghiacciol|popsicle/i,"Popsicle Planet"],[/tambur|drum/i,"Drum Planet"],[/palloncin|balloon/i,"Balloon Planet"],[/orolog|clock/i,"Clock Planet"],[/scarpe giganti|giant shoes/i,"Giant Shoes Planet"],[/nuvole solide|solid clouds/i,"Solid Clouds Planet"],[/telecomand|remote control/i,"Remote Control Planet"],[/gelatina|jelly/i,"Jelly Planet"],[/specchio|mirror/i,"Mirror Planet"],[/calzini|socks/i,"Sock Planet"],[/bolle|bubbles/i,"Bubble Planet"],[/lumache|snails/i,"Turbo Snail Planet"],[/gravit/i,"Crazy Gravity Planet"],[/denti|teeth/i,"Teeth Planet"],[/eco visiva|visual echo/i,"Visual Echo Planet"],[/formaggio|cheese/i,"Cheese Planet"],[/punto interrogativo|question mark/i,"Question Mark Planet"]];
const slug=s=>s.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g,"")
 .replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,"").slice(0,60)||"aion-video";
export function generatePublishMetadata(v={}){
 const raw=[v.title,v.note,v.filename,v.storyboard,v.caption].filter(Boolean).join(" ");
 const topic=(TOPICS.find(([re])=>re.test(raw))||[])[1]||null;
 const cleanTitle=!isTmpName(v.title)?String(v.title).trim():null;
 const planet=(PLANETS.find(([re])=>re.test(raw))||[])[1]||null;
 const ep=(raw.match(/(?:ep\.?|episodio|episode)\s*(\d{1,3})/i)||[])[1]||null;
 const specific=planet?("The Astronaut Landed on "+planet+(ep?" | Ep. "+ep:"")):null;
 const title=(specific||topic?.title||cleanTitle||"A Tiny AION Adventure You Won't Expect").slice(0,92);
 const hook=topic?.hook||"Wait for the twist at the end…";
 const tags=[...new Set([...(topic?.tags||[]),...BASE])];
 const hashtag=(n,extra=[])=>[...new Set([...extra,...tags])].slice(0,n).map(t=>"#"+t).join(" ");
 const disclosure="Made with AI by AION-STUDIO.";
 const desc=(n,extra)=>[hook,disclosure,hashtag(n,extra)].join("\n");
 const metadata={
  title:title+" #shorts",hook,cleanFilename:slug(title)+".mp4",
  coverText:topic?.cover||"WAIT FOR IT!",
  thumbnail:{text:topic?.cover||"WAIT FOR IT!",frameAt:topic?.thumbAt??.5,
   note_it:"Usa il frame al "+Math.round((topic?.thumbAt??.5)*100)+"% del video, personaggio grande, testo copertina massimo 3 parole."},
  playlist:topic?.playlist||"AION Shorts",
  audience:{madeForKids:false,ageRestriction:"none",
   note_it:"Pubblico generale: seleziona «No, non è destinato ai bambini». Nessun limite di età."},
  aiDisclosure:{required:true,text:disclosure,
   note_it:"Attiva l'etichetta contenuto generato/alterato con IA su YouTube e TikTok."},
  visibility:"public",promotion:"none",
  schedule:{suggestion_it:"Pubblica ora oppure programma alle 18:30 (ora di Roma), fascia forte per Shorts/Reels.",
   time:"18:30",timezone:"Europe/Rome"},
  pinnedComment:"What should happen in the next episode? 👇",
  platforms:{
   youtube:{handle:"@AION-STUDIO-i7z",url:"https://www.youtube.com/@AION-STUDIO-i7z",uploadUrl:"https://www.youtube.com/upload",title:title+" #shorts",description:desc(8),hashtags:hashtag(8),
    playlist:topic?.playlist||"AION Shorts",audience:"not_made_for_kids",visibility:"public"},
   tiktok:{handle:"@aionstudio2026",url:"https://www.tiktok.com/@aionstudio2026",uploadUrl:"https://www.tiktok.com/upload",description:desc(10),hashtags:hashtag(10),coverText:topic?.cover||"WAIT FOR IT!",
    whoCanView:"everyone",aiLabel:true},
   instagram:{handle:"",url:"",uploadUrl:"",description:desc(15,["reels","instacartoon"]),hashtags:hashtag(15,["reels"]),
    coverText:topic?.cover||"WAIT FOR IT!",aiLabel:true}},
  validation:[]};
 metadata.validation=validatePublishMetadata(metadata,v);
 return metadata;
}
export function validatePublishMetadata(m,v={}){
 const checks=[
  ["Titolo senza nome temporaneo",!isTmpName(m.title)&&m.title.length<=100],
  ["Descrizione YouTube pronta",!!m.platforms?.youtube?.description],
  ["Descrizione TikTok pronta",!!m.platforms?.tiktok?.description],
  ["Hashtag per piattaforma",!!m.platforms?.youtube?.hashtags&&!!m.platforms?.tiktok?.hashtags],
  ["Miniatura/copertina definita",!!m.thumbnail?.text],
  ["Playlist suggerita",!!m.playlist],
  ["Pubblico COPPA definito",m.audience?.madeForKids===false],
  ["Dichiarazione IA presente",m.aiDisclosure?.required===true],
  ["Visibilità pubblica",m.visibility==="public"],
  ["Nome file pulito",!isTmpName(m.cleanFilename)],
  ["Canali veri YouTube e TikTok",m.platforms?.youtube?.handle==="@AION-STUDIO-i7z"&&m.platforms?.tiktok?.handle==="@aionstudio2026"],
  ["Video presente",!!(v.src||v.url||v.filename||v.id)],
  ["Titolo e caption in inglese",!/\b(pianeta|episodio|criceto|gara|mostro|cavernicolo)\b/i.test(m.title+" "+(m.platforms?.youtube?.description||""))],
  ["Upload manuale pronto YouTube/TikTok",!!m.platforms?.youtube?.uploadUrl&&!!m.platforms?.tiktok?.uploadUrl],
  ["Hashtag entro limiti piattaforma",(m.platforms?.youtube?.hashtags.match(/#/g)||[]).length<=8&&(m.platforms?.tiktok?.hashtags.match(/#/g)||[]).length<=10]];
 return checks.map(([name,ok])=>({name,ok:!!ok,
  next_it:ok?"Pronto.":"Da completare prima di pubblicare."}));
}
export const metadataReady=m=>!!m&&m.validation.every(c=>c.ok);
