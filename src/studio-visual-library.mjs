// Original reusable 2.5D cartoon art-direction references, not generated images or model endpoints.
// The original 25 presets are retained; selection depends on explicit scene content, not rotation.
// Each row has an ID, English/Italian search phrases, and a concise visual instruction.
const source={
 character:`creature|creature,animal,creatura,animale|species-consistent silhouette and expressive eyes
human|human,woman,man,person,uomo,donna,persona|stable facial proportions and expressive cartoon acting
robot|robot,android,androide|consistent mechanical joints and readable panel shapes
fantasy|wizard,elf,mago,elfo|distinct costume silhouette and consistent fantasy features
dinosaur|dinosaur,dinosauro,raptor,velociraptor|stable species anatomy, proportions and readable prehistoric silhouette
dragon|dragon,drago|consistent scales, wing shapes and expressive head design
bird|bird,uccello,eagle,owl,aquila,gufo|consistent feather groupings and clear beak profile
fox|fox,volpe|stable ears, muzzle and tail shape
wolf|wolf,lupo|consistent muzzle, ears and fur pattern
cat|cat,gatto|readable whisker shapes and fixed coat pattern
dog|dog,cane|consistent ear and muzzle proportions
insect|insect,beetle,insetto|stylized segmented anatomy and stable shell markings
aquatic|fish,whale,dolphin,pesce,balena,delfino|consistent fin shapes and smooth aquatic silhouettes
ghost|ghost,spirit,fantasma,spirito|stable translucent contour and restrained glow
golem|golem,stone creature|consistent stone plates and distinctive cracks
plant|sentient plant,plant creature,pianta vivente|consistent leaf contours and organic shapes
pirate|pirate,pirata|recognizable costume palette and facial silhouette
astronaut|astronaut,astronauta|consistent helmet shape and suit markings
knight|knight,cavaliere|consistent armor silhouette and emblems
child|child,boy,girl,bambino,bambina|age-appropriate proportions and expressive, natural features
elder|elderly,old woman,old man,anziano,anziana|consistent mature facial features and expressive eyes
shadow|shadow creature,creatura d'ombra|distinct dark silhouette separated from the background
`,
 environment:`forest|forest,jungle,woods,foresta,giungla,bosco|layered painted vegetation and readable paths
desert|desert,canyon,deserto|painted rock formations and distant warm haze
city|city,street,urban,citta,strada|coherent stylized architecture and street perspective
ocean|ocean,sea,mare,oceano|layered painted water and atmospheric horizon
space|space,cosmic,planet,spazio,pianeta|coherent cosmic silhouettes and restrained luminous accents
interior|room,interior,stanza|consistent room perspective and layered props
waterfall|waterfall,cascata|layered rock shelves and readable cascading water
swamp|swamp,marsh,palude|foreground reeds, still water and hazy silhouettes
rainforest|rainforest,foresta pluviale|dense canopy layers and scattered light openings
mountain|mountain,montagna,peak,vetta|layered mountain silhouettes and aerial perspective
cave|cave,cavern,grotta,caverna|readable rock layers, motivated pools of light
volcano|volcano,volcanic,vulcano|strong basalt shapes and controlled heat haze
tundra|tundra,ice field,distesa ghiacciata|broad icy planes and cool atmospheric layers
snow_forest|snowy forest,bosco innevato|snow-laden silhouettes and pale depth layers
beach|beach,shore,spiaggia,riva|clear shoreline, sand gradients and layered surf
river|river,stream,fiume,torrente|directional water and consistent bank geography
lake|lake,pond,lago,stagno|still reflection planes and distant shore layers
underwater|underwater,subacqueo,sott'acqua|soft underwater color falloff and clear silhouettes
reef|coral reef,barriera corallina|layered stylized coral and readable swimming space
grassland|grassland,meadow,prateria,prato|layered grasses and broad open negative space
farm|farm,barn,fattoria,granaio|coherent rustic structures and painted field layers
village|village,borgo,villaggio|consistent small-town architecture and alley depth
market|market,bazaar,mercato|readable stalls and coherent crowd depth
harbor|harbor,port,dock,porto,molo|consistent pier perspective, water and distant vessels
canal|canal,canale|layered canal banks, stone bridges and water reflections
station|station,platform,stazione,banchina|coherent track perspective and architectural rhythm
train|train,tram,carriage,treno,vagone|consistent carriage geometry and window spacing
castle|castle,fortress,castello,fortezza|clear stone masses and coherent architectural scale
library|library,bookshop,biblioteca,libreria|layered shelves with no readable writing
laboratory|laboratory,lab,laboratorio|coherent equipment shapes and controlled reflections
workshop|workshop,garage,officina|readable tools and consistent workspace geometry
kitchen|kitchen,cucina|coherent counter planes and motivated warm light
bedroom|bedroom,camera da letto|stable furnishing layout and soft layered depth
ruins|ruins,abandoned temple,rovine|coherent broken stone and clear pathways
spaceship|spaceship,spacecraft,astronave|stable vessel interior or exterior geometry
floating_island|floating island,isola volante|distinct layered floating landmasses and depth
`,
 lighting:`night|night,moonlight,notte|cool moonlit shadows with controlled warm accents
sunset|sunset,golden hour,tramonto|golden rim light and warm painted gradients
storm|storm,tempesta|cool diffuse light and dramatic cloud contrast
day|daylight,midday,mezzogiorno,luce diurna|clear daylight and readable cel shadows
dawn|dawn,sunrise,alba|soft peach horizon and cool foreground shadows
twilight|twilight,blue hour,crepuscolo|deep blue gradients and gentle warm accents
overcast|overcast,cloudy,nuvoloso|soft broad shadows and subdued contrast
fog|fog,mist,nebbia|muted distance layers and restrained edge light
lantern|lantern,lanterna|localized warm pool of light with stable direction
candle|candle,candela|small warm source, gentle shadow falloff
firelight|firelight,bonfire,campfire,falo|warm motivated highlights and cool surrounding shadows
neon|neon,luminescent sign|controlled colored edges, no readable lettering
torch|torch,flashlight,torcia|focused motivated light and consistent shadow direction
underwater_light|underwater light,caustics,caustiche|subtle filtered highlights and depth falloff
snow_light|snow light,luce sulla neve|soft reflected cool light and readable contours
eclipse|eclipse,eclissi|controlled rim light against a dark environment
silhouette_light|backlit,backlight,controluce|clear silhouetted contour and separated planes
window_light|window light,luce dalla finestra|soft directional window light and coherent shadows
spotlight|spotlight,projector,riflettore|focused pool of light without clipping
magic_light|glowing crystal,magic light,luce magica|localized luminous accents, stable character palette
`,
 camera:`close|close up,close-up,primo piano|expressive facial framing, stable head proportions
wide|wide shot,establishing,campo lungo|wide composition with layered depth
action|action shot,inquadratura d'azione|clear action silhouette and directional composition
extreme_close|extreme close up,extreme close-up,primissimo piano|stable facial detail and precise framing
medium|medium shot,mezzo busto,piano medio|clear acting and readable foreground separation
long|long shot,total shot,campo totale|consistent subject scale and environment geography
low|low angle,dal basso|coherent low-angle perspective
high|high angle,dall'alto|coherent high-angle perspective
bird_eye|bird's eye,overhead,zenitale|stable overhead spatial relationships
over_shoulder|over the shoulder,over-the-shoulder,oltre la spalla|consistent eyeline and foreground framing
profile|profile shot,profilo,laterale|stable profile silhouette and direction
two_shot|two shot,two-shot,inquadratura a due|clear relationship and consistent screen direction
pov|point of view,pov,soggettiva|coherent character viewpoint
dutch|dutch angle,inclinata|intentional consistent frame tilt
detail|insert shot,detail shot,dettaglio|readable object detail and stable scale
tracking|tracking shot,carrellata|continuous spatial direction and subject alignment
static|static shot,locked camera,camera fissa|stable framing without unintended reframing
pan|pan shot,panoramic shot,panoramica|consistent camera axis and horizon
tilt|tilt shot,inclinazione camera|stable spatial continuity through the tilt
`,
 motion:`chase|run,runs,running,chase,correre,corre,inseguimento|grounded foot contact and directional continuity
dialogue|speaks,talks,dialogue,parla,dialogo|natural gestures and stable framing
flight|fly,flies,flight,vola,volare|smooth directional movement and consistent silhouette
quiet|resting,breathing,riposo,respira|restrained secondary motion within the prescribed action
walk|walk,walks,walking,cammina,camminare|consistent weight transfer and ground contact
sprint|sprint,sprints,scatta,scattare|readable acceleration and clear destination
jump|jump,jumps,leap,leaps,salta,saltare|clear preparation, arc and landing
fall|fall,falls,falling,cade,cadere|coherent gravity and stable silhouette
climb|climb,climbs,arrampica,arrampicarsi|clear contact and progressive ascent
crawl|crawl,crawls,striscia,strisciare|stable surface contact and readable direction
swim|swim,swims,swimming,nuota|consistent movement direction and water displacement
dive|dive,dives,tuffo,si tuffa|clear trajectory and readable entry
turn|turn,turns,si volta,gira|stable proportions and coherent pivot
reach|reach,reaches,allunga,raggiunge|readable intention and single continuous gesture
grab|grab,grabs,afferra,prende|precise contact with the specified object
push|push,pushes,spinge|clear force direction and stable object contact
pull|pull,pulls,tira,trascina|coherent resistance and controlled movement
dodge|dodge,dodges,schiva|readable change of direction and clear silhouette
block|block,blocks,parata,para|clear defensive gesture and readable endpoint
fight|fight,fights,combat,combatte,lotta|one prescribed action with clear timing and spacing
slide|slide,slides,scivola|continuous surface interaction and readable stopping point
roll|roll,rolls,rotola|coherent rotation and stable silhouette
lift|lift,lifts,solleva|clear weight shift and object continuity
throw|throw,throws,lancia|readable release and continuous trajectory
ride|ride,rides,cavalca|stable contact between rider and mount
drive|drive,drives,guida|consistent vehicle direction and spatial continuity
open|opens,opening,apre|stable hinge or moving geometry and clear endpoint
close_object|closes,closing,chiude|consistent moving geometry and clear endpoint
point|points,pointing,indica|single readable gesture and stable framing
emerge|emerges,emerge,emergere|consistent reveal direction and silhouette
`,
 effects:`rain|rain,pioggia|restrained directional rain and coherent wet reflections
dust|dust,polvere|subtle dust trails following the action
magic|magic,magia|controlled luminous particles that preserve readability
snow|snow,neve|layered gentle snow with consistent wind direction
smoke|smoke,fumo|layered smoke with readable subject separation
steam|steam,vapore|soft localized vapor and coherent upward drift
sparks|sparks,scintille|sparse motivated sparks around the specified source
embers|embers,braci|restrained warm particles with clear trajectories
fire|fire,flames,fuoco,fiamme|coherent stylized flame shapes and controlled glow
water_splash|splash,schizzi|localized water displacement with coherent direction
ripples|ripples,increspature|subtle concentric or directional water ripples
reflection|reflection,riflesso|coherent reflected shapes and stable light direction
wind|wind,vento|consistent wind direction in existing environmental elements
leaves|falling leaves,foglie cadenti|restrained leaves following one wind direction
petals|petals,petali|sparse layered petals without obscuring the subject
bubbles|bubbles,bolle|restrained bubbles with coherent depth
lightning|lightning,fulmine|brief motivated highlights with readable silhouettes
mist|mist,foschia|subtle distance haze without hiding the subject
debris|debris,detriti|limited motivated debris with clear spatial direction
glow|glow,glowing,bagliore|controlled localized glow preserving color identity
ice|ice crystals,cristalli di ghiaccio|restrained faceted ice details and cool highlights
pollen|pollen,polline|sparse softly lit particles with depth separation
heat|heat haze,aria rovente|subtle background heat distortion, stable subject outline
shadow_effect|moving shadow,ombra mobile|coherent source direction and stable geometry
`
};
const normalize=value=>String(value??"").normalize("NFD").replace(/\p{M}/gu,"").toLowerCase().replace(/[^\p{L}\p{N}]+/gu," ").trim();
export const VISUAL_LIBRARY=Object.freeze(Object.fromEntries(Object.entries(source).map(([group,rows])=>[group,Object.freeze(rows.trim().split("\n").map(row=>{
 const [id,words,guide]=row.split("|");return Object.freeze({id,tags:Object.freeze(words.split(",").map(normalize)),guide});
}))])));
export function visualLibrarySummary(){
 const groups=Object.fromEntries(Object.entries(VISUAL_LIBRARY).map(([group,profiles])=>[group,profiles.length]));
 return {total:Object.values(groups).reduce((a,b)=>a+b,0),groups,kind:"original_prompt_references"};
}
// Most specific phrase wins. A shot's explicit framing and a scene's actual motion are authoritative.
// No unrelated presets, randomly assigned traits, added characters or invented actions.
function match(group,value){
 const hay=" "+normalize(value)+" ";let best=null,score=0;
 for(const p of VISUAL_LIBRARY[group])for(const tag of p.tags){
  if(tag&&hay.includes(" "+tag+" ")&&tag.length>score){best=p;score=tag.length;}
 }
 return best;
}
export function visualPresets(scene={},location=""){
 const drawing=scene.disegno??"",motion=scene.moto??"",shot=scene.inquadratura??"";
 const byGroup={
  character:match("character",drawing),environment:match("environment",drawing)||match("environment",location),
  lighting:match("lighting",drawing)||match("lighting",location),
  camera:match("camera",shot),motion:match("motion",motion),effects:match("effects",drawing)
 };
 return Object.fromEntries(Object.entries(byGroup).filter(([,p])=>p));
}
// Short references only; never send the whole library to a model or change the original script.
export function storyboardReferences(rows=[],location=""){
 const text=rows.map(b=>[b?.testo,b?.azione].filter(Boolean).join(" ")).join(" ");
 const found=visualPresets({disegno:text,moto:text},location),out={};
 for(const group of ["environment","character","lighting","motion","effects"]){
  const p=found[group];if(!p)continue;
  const candidate={...out,[group]:p.guide};
  if(new TextEncoder().encode(JSON.stringify(candidate)).length<=360)out[group]=p.guide;
 }
 return out;
}
