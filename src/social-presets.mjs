// Hashtag e caption preimpostati per l'Import center.
// Sono preset consigliati, non promesse di viralità: Master li vede, li modifica e li salva col video.
// Inglese prima (più portata), italiano come variante. Ogni piattaforma ha conteggio e formato suoi.

export const SOCIAL_LANGS=[
 {id:"en",name:"English (consigliato)"},
 {id:"it",name:"Italiano"}
];

export const CONTENT_TYPES=[
 {id:"arena",name:"Arena · mostri vs umani",emoji:"⚔️",
  hook:{en:"Humans vs monsters in the AION ARENA — who survives?",it:"Umani contro mostri nella AION ARENA: chi sopravvive?"},
  question:{en:"Who should fight next? Comment your pick 👇",it:"Chi deve combattere nel prossimo episodio? Scrivilo nei commenti 👇"},
  hashtags:{
   en:["#arena","#monsters","#humansvsmonsters","#cartoonfight","#animation","#animatedseries","#bossfight","#epicbattle","#aionstudio","#aivideo"],
   it:["#arena","#mostri","#umanicontromostri","#animazione","#cartoni","#scontro","#episodio","#aionstudio","#aivideo","#viralitalia"]}},
 {id:"racing",name:"Gara cartoon",emoji:"🏁",
  hook:{en:"The craziest cartoon race ever — wait for the photo finish!",it:"La gara cartoon più pazza di sempre: aspetta il fotofinish!"},
  question:{en:"Who deserved to win? Tell us in the comments 👇",it:"Chi meritava di vincere? Diccelo nei commenti 👇"},
  hashtags:{
   en:["#cartoonrace","#racing","#animation","#funnycartoon","#photofinish","#animatedseries","#hamster","#aionstudio","#aivideo","#fyp"],
   it:["#gara","#cartoni","#animazione","#criceto","#fotofinish","#divertente","#episodio","#aionstudio","#aivideo","#viralitalia"]}},
 {id:"prehistoric",name:"Cavernicoli · WHO EATS TONIGHT?",emoji:"🦬",
  hook:{en:"They took down the prey... but they weren't the only ones who wanted it.",it:"Hanno abbattuto la preda... ma non erano gli unici a volerla."},
  question:{en:"Who eats tonight? You decide the next episode 👇",it:"Chi mangia stasera? Decidi tu il prossimo episodio 👇"},
  hashtags:{
   en:["#whoeatstonight","#caveman","#prehistoric","#buffalo","#gorilla","#sabertooth","#animation","#cartoon","#aionstudio","#aivideo"],
   it:["#chimangiastasera","#cavernicoli","#bufalo","#gorilla","#tigredaientiasciabola","#animazione","#cartoni","#aionstudio","#aivideo","#viralitalia"]}},
 {id:"brand",name:"AION STUDIO · brand",emoji:"🦁",
  hook:{en:"AION is back with a brand new episode.",it:"AION è tornato con un nuovo episodio."},
  question:{en:"Follow AION STUDIO for the next episode 👇",it:"Segui AION STUDIO per il prossimo episodio 👇"},
  hashtags:{
   en:["#aionstudio","#aion","#animationstudio","#cartoon","#animatedseries","#newepisode","#aivideo","#fyp"],
   it:["#aionstudio","#aion","#animazione","#cartoni","#nuovoepisodio","#serieanimata","#aivideo","#viralitalia"]}},
 {id:"viral",name:"Virale generale",emoji:"🔥",
  hook:{en:"Wait for the ending… you won't believe it.",it:"Aspetta il finale… non ci crederai."},
  question:{en:"What should happen in part 2? 👇",it:"Cosa deve succedere nella parte 2? 👇"},
  hashtags:{
   en:["#viral","#fyp","#animation","#cartoon","#funny","#mustwatch","#aivideo","#aionstudio"],
   it:["#virale","#perte","#animazione","#cartoni","#divertente","#davedere","#aivideo","#viralitalia"]}}
];
export const contentTypeOf=id=>CONTENT_TYPES.find(c=>c.id===id)??CONTENT_TYPES[0];

// Conteggio e formato per piattaforma: TikTok pochi e mirati, Instagram più spazio,
// YouTube Shorts titolo forte + #shorts sempre.
export const SOCIAL_PLATFORMS=[
 {id:"tiktok",name:"TikTok",maxTags:6,extra:["#fyp"]},
 {id:"instagram",name:"Instagram Reels",maxTags:10,extra:["#reels"]},
 {id:"youtube",name:"YouTube Shorts",maxTags:5,extra:["#shorts"]}
];
export const platformOf=id=>SOCIAL_PLATFORMS.find(p=>p.id===id)??SOCIAL_PLATFORMS[0];

const cleanTag=t=>{
 const s=String(t??"").trim().toLowerCase().replace(/^#+/,"").replace(/[^a-z0-9_àèéìòù]/gi,"");
 return s?"#"+s:null;
};
export function normalizeHashtags(input,max=20){
 const list=Array.isArray(input)?input:String(input??"").split(/[\s,]+/);
 return [...new Set(list.map(cleanTag).filter(Boolean))].slice(0,max);
}

export function presetHashtags(contentType="arena",lang="en",platform=null){
 const type=contentTypeOf(contentType),l=lang==="it"?"it":"en";
 let tags=[...type.hashtags[l]];
 if(platform){
  const p=platformOf(platform);
  tags=[...new Set([...p.extra,...tags])].slice(0,p.maxTags);
  // La disclosure IA resta sempre, anche quando tagliamo per la piattaforma.
  if(!tags.includes("#aivideo")){if(tags.length<p.maxTags)tags.push("#aivideo");else tags[tags.length-1]="#aivideo"}
 }
 return tags;
}

const disclosure={en:"Made with AI.",it:"Video generato con IA."};

// Caption pronta da pubblicare per una piattaforma: titolo, hook, domanda per i commenti,
// disclosure IA e hashtag nel conteggio giusto per quella piattaforma.
export function captionFor({title="",purpose="publish",contentType="arena",lang="en",platform="tiktok",hashtags=null}={}){
 const type=contentTypeOf(contentType),l=lang==="it"?"it":"en",p=platformOf(platform);
 const cleanTitle=String(title??"").replace(/\s+/g," ").trim().slice(0,100);
 const tags=hashtags&&normalizeHashtags(hashtags).length
  ?[...new Set([...p.extra,...normalizeHashtags(hashtags)])].slice(0,p.maxTags)
  :presetHashtags(contentType,l,p.id);
 if(!tags.includes("#aivideo")){if(tags.length<p.maxTags)tags.push("#aivideo");else tags[tags.length-1]="#aivideo"}
 const headline=cleanTitle||type.hook[l];
 const ytTitle=(headline+(headline.toLowerCase().includes("#shorts")?"":" #shorts")).slice(0,100);
 const lines=p.id==="youtube"
  ?[type.hook[l],type.question[l],disclosure[l],tags.join(" ")]
  :[headline,type.hook[l]===headline?"":type.hook[l],type.question[l],disclosure[l],tags.join(" ")];
 return {platform:p.id,title:p.id==="youtube"?ytTitle:headline,
  text:lines.filter(Boolean).join("\n").slice(0,900),hashtags:tags};
}

// Pacchetto social completo da salvare col video: scelta dell'utente + caption per ogni canale scelto.
export function socialPack({title="",purpose="publish",contentType="arena",lang="en",hashtags=null,channels=null}={}){
 const type=contentTypeOf(contentType),l=lang==="it"?"it":"en";
 const tags=hashtags&&normalizeHashtags(hashtags).length?normalizeHashtags(hashtags):presetHashtags(type.id,l);
 const wanted=(Array.isArray(channels)&&channels.length?channels:SOCIAL_PLATFORMS.map(p=>p.id))
  .filter(c=>SOCIAL_PLATFORMS.some(p=>p.id===c));
 const captions={};
 for(const c of [...new Set(wanted)])
  captions[c]=captionFor({title,purpose,contentType:type.id,lang:l,platform:c,hashtags:tags});
 return {contentType:type.id,lang:l,hashtags:tags,captions};
}

export function validateSocial(x,{title="",purpose="publish",channels=null}={}){
 if(x==null)return socialPack({title,purpose,channels});
 if(typeof x!=="object"||Array.isArray(x))throw Error("Invalid social");
 const contentType=String(x.contentType??"arena");
 if(!CONTENT_TYPES.some(c=>c.id===contentType))throw Error("Invalid content type");
 const lang=String(x.lang??"en");
 if(!SOCIAL_LANGS.some(l=>l.id===lang))throw Error("Invalid social language");
 const hashtags=x.hashtags==null?null:normalizeHashtags(x.hashtags);
 if(x.hashtags!=null&&!hashtags.length)throw Error("Invalid hashtags");
 return socialPack({title,purpose,contentType,lang,hashtags,channels});
}

export const SOCIAL_PRESETS={
 langs:SOCIAL_LANGS,contentTypes:CONTENT_TYPES,platforms:SOCIAL_PLATFORMS,
 note:"Preset consigliati, modificabili prima del salvataggio. Nessuna promessa di viralità: contano hook, retention e commenti."
};
