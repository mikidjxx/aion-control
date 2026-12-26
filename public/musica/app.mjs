import {NOTES,LETTERS,SCALES,PARTS,DRUMS,STYLES,STEPS,BAR,BANDS,TARGETS,song as ready,surprise,setKey,cleanSong,scaleNotes,inScale,noteName,hz,midiOf,bandLevels,judge,correction,spectrum,loudness,peakOf,likeness,findBeat,wav,clock} from "./theory.mjs";
import {engine,renderSong,SHOTS,EQ} from "./engine.mjs";
import {opus,base64} from "./opus.mjs";
import {drawSky} from "./sky.mjs";
const E=x=>String(x??"").replace(/[&<>"']/g,c=>"&#"+c.charCodeAt(0)+";"),it=(n,d=1)=>Number(n).toLocaleString("it-IT",{maximumFractionDigits:d});
const TABS={gioca:"Gioca",componi:"Componi",dj:"DJ",frequenze:"Frequenze",tracce:"Le mie tracce"};
const EFFECTS={eco:"Eco",sala:"Riverbero",onda:"Onda",taglio:"A scatti"};
const opt=(list,now)=>list.map(([v,t])=>'<option value="'+E(v)+'"'+(String(v)===String(now)?" selected":"")+">"+E(t)+"</option>").join("");
const slide=(name,label,min,max,step,value,more="",show="")=>'<label class="mz-slide"><span>'+label+(show===null?"":' <output>'+show+"</output>")+'</span><input type="range" data-m="'+name+'" min="'+min+'" max="'+max+'" step="'+step+'" value="'+value+'" '+more+"></label>";
const box=(title,body,side="")=>'<section class="panel"><div class="bar"><h2>'+title+"</h2>"+side+"</div>"+body+"</section>";
// Le registrazioni restano in questo browser: sono troppo grandi per la memoria semplice.
const shelf=()=>new Promise((ok,no)=>{const r=indexedDB.open("aion-musica",1);r.onupgradeneeded=()=>r.result.createObjectStore("suoni",{keyPath:"id"});r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
const store=async(mode,f)=>{const base=await shelf();try{return await new Promise((ok,no)=>{const t=base.transaction("suoni",mode),r=f(t.objectStore("suoni"));t.oncomplete=()=>ok(r.result);t.onerror=t.onabort=()=>no(t.error)})}finally{base.close()}};
const save=(blob,name)=>{const a=document.createElement("a");a.href=URL.createObjectURL(blob);a.download=name.replace(/[^\p{L}\p{N} ._-]/gu,"").trim()||"aion";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),20000)};
const channels=b=>Array.from({length:Math.min(2,b.numberOfChannels)},(_,i)=>b.getChannelData(i));
const LONGEST=600;
export async function start(root,bridge){
 const link=document.createElement("link");link.rel="stylesheet";link.href="/musica/style.css";const styled=new Promise(r=>{link.onload=link.onerror=r});document.head.append(link);
 const [au]=await Promise.all([engine(),styled]);
 let tab="gioca",part="lead",bar=0,easy=true,low={bass:28,chords:48,lead:60},undo=[],armed=false,visible=true,busy="",fading=null,recordAt=0,phone=false,target="canzone",eq=Array(7).fill(0),average=null,verdict=null,verdictAt=0,report=null,volume=.8,cross=0,songs=[],sounds=[],told="",news=null,newsTimer=0,frame=0,lastStep=-1,drag=null;
 const slow={};// posizione dei comandi dei piatti, per ridisegnare la pagina senza azzerarli
 const board=[0,1].map(()=>({vol:.9,filter:0,eq:[0,0,0],from:""}));
 try{songs=(JSON.parse(localStorage.getItem("aion.brani"))??[]).map(cleanSong).filter(Boolean);const last=cleanSong(JSON.parse(localStorage.getItem("aion.brano")));if(last)au.setSong(last)}catch{}
 store("readonly",s=>s.getAll()).then(x=>{sounds=x.sort((a,b)=>b.id-a.id);if(tab==="tracce")draw()}).catch(()=>{});
 let keepTimer=0;const keep=()=>{clearTimeout(keepTimer);keepTimer=setTimeout(()=>{try{localStorage.setItem("aion.brano",JSON.stringify(au.song))}catch{}},400)};
 const keepSongs=()=>{try{localStorage.setItem("aion.brani",JSON.stringify(songs));return true}catch{tell("Lo spazio di questo browser è finito: esporta o cancella qualche brano.");return false}};
 root.innerHTML='<div class="mz stack"><section class="mz-stage"><canvas id="mz-sky" role="img" aria-label="Città notturna: ogni palazzo sale con la sua fascia di frequenze, dai bassi a sinistra agli acuti a destra"></canvas><div class="mz-title"><h2 id="mz-title"></h2><p id="mz-sub"></p></div><div class="mz-axis"><span>Bassi</span><span>Medi</span><span>Acuti</span></div></section>'+
  '<div class="mz-bar"><button class="primary mz-play" data-m="play" id="mz-play"></button><div class="mz-tempo"><button data-m="slower" aria-label="Più lento">−</button><label><b id="mz-bpm"></b><small>battiti al minuto</small></label><button data-m="faster" aria-label="Più veloce">+</button></div>'+slide("volume","Volume",0,1,.01,volume,"",null)+'<button data-m="record" id="mz-rec"></button></div>'+
  '<p class="mz-agents" id="mz-agents" aria-live="polite"></p><p class="mz-say" id="mz-say" role="status"></p><div class="mz-tabs" role="tablist">'+Object.entries(TABS).map(([k,t])=>'<button role="tab" data-tab="'+k+'">'+t+"</button>").join("")+'</div><div id="mz-body" class="stack"></div></div>';
 const $=id=>root.querySelector("#"+id),body=$("mz-body");
 let sayTimer=0;function tell(t,stay){clearTimeout(sayTimer);$("mz-say").textContent=t;if(t&&!stay)sayTimer=setTimeout(()=>{$("mz-say").textContent=""},7000)}
 // --- Pagine -------------------------------------------------------------------------------------------------------
 const pages={
  gioca:()=>box("Scegli l’atmosfera",'<div class="mz-styles">'+Object.entries(STYLES).map(([k,s])=>'<button data-m="style" data-v="'+k+'" aria-pressed="'+(au.song.style===k)+'"><b>'+s.name+"</b><small>"+s.mood+"</small></button>").join("")+'</div>','<button class="primary" data-m="surprise">Sorprendimi</button>')+
   box("Accendi e spegni i giri",'<p>Qualsiasi combinazione va d’accordo. Mentre suona, un giro nuovo entra alla battuta successiva.</p><div class="mz-pads">'+Object.entries(PARTS).map(([p,x])=>'<div class="mz-row mz-'+p+'"><h3>'+x.name+"</h3>"+x.slots.map((t,i)=>'<button class="mz-pad" data-m="slot" data-p="'+p+'" data-i="'+i+'">'+t+"</button>").join("")+"</div>").join("")+"</div>")+
   '<div class="grid two">'+box("Effetti",'<div class="mz-chips">'+Object.entries(EFFECTS).map(([k,t])=>'<button data-m="effect" data-v="'+k+'" aria-pressed="'+(au.effects[k]>0)+'">'+t+"</button>").join("")+"</div>")+
   box("Colpi di scena",'<div class="mz-chips">'+Object.entries(SHOTS).map(([k,t])=>'<button data-m="shot" data-v="'+k+'">'+t+"</button>").join("")+"</div>")+"</div>"+
   box("Suoni e volumi",'<div class="grid two">'+Object.keys(PARTS).map(p=>'<div class="mz-sound"><label>'+PARTS[p].name+" "+pickSound(p)+"</label>"+slide("level","Volume",0,1,.01,au.song.parts[p].vol,'data-p="'+p+'"',null)+"</div>").join("")+"</div>"),
  componi:()=>{const s=au.song,x=PARTS[part],drums=part==="drums";return box("La tua musica",
    '<div class="mz-chips mz-four" role="group" aria-label="Parte">'+Object.entries(PARTS).map(([k,v])=>'<button class="mz-'+k+'" data-m="part" data-v="'+k+'" aria-pressed="'+(k===part)+'">'+v.name+"</button>").join("")+"</div>"+
    '<div class="mz-fields"><label>Suono '+pickSound(part)+'</label><label>Giro <select data-m="edit">'+opt(x.slots.map((t,i)=>[i,t]),slotNow())+"</select></label>"+
    (drums?"":'<label>Tonalità <select data-m="root">'+opt(NOTES.map((n,i)=>[i,n+" · "+LETTERS[i]]),s.root)+'</select></label><label>Scala <select data-m="scale">'+opt(Object.entries(SCALES).map(([k,v])=>[k,v[0]]),s.scale)+"</select></label>")+"</div>"+
    (drums?"":'<label class="mz-check"><input type="checkbox" data-m="easy" '+(easy?"checked":"")+"> Mostra solo le note che stanno bene insieme</label>")+
    '<div class="bar mz-gridbar"><div class="mz-chips mz-four" role="group" aria-label="Battuta">'+[0,1,2,3].map(b=>'<button data-m="bar" data-v="'+b+'" aria-pressed="'+(b===bar)+'">Battuta '+(b+1)+'</button>').join("")+"</div>"+(drums?"":'<div class="mz-chips"><button data-m="octave" data-v="-12">Più gravi</button><button data-m="octave" data-v="12">Più acute</button></div>')+"</div>"+
    '<div class="mz-grid" id="mz-grid" role="grid" aria-label="Griglia delle note"></div><p class="mz-hint">'+(drums?"Tocca per mettere un colpo, tocca ancora per toglierlo.":"Tocca per mettere una nota, trascina a destra per allungarla, tocca ancora per toglierla.")+"</p>"+
    '<div class="mz-chips"><button data-m="undo"'+(undo.length?"":" disabled")+'>Annulla</button><button data-m="copybar">Copia questa battuta nelle altre</button><button data-m="clear">Svuota il giro</button><button class="primary" data-m="keep">Salva il brano</button></div>')+
   box(drums?"Suona la batteria":"Suona la tastiera",'<div class="mz-keys'+(drums?" mz-drumkeys":"")+'" id="mz-keys">'+keys()+'</div><p class="mz-hint">Dal computer usa i tasti A S D F G H J K'+(drums?".":", con W E T Y U per i tasti neri.")+"</p>",'<button data-m="arm" aria-pressed="'+armed+'">'+(armed?"Scrivo ciò che suoni":"Scrivi ciò che suono")+"</button>")},
  dj:()=>box("Mixer",'<div class="mz-cross"><b>A</b><input type="range" data-m="cross" aria-label="Crossfader: da A a B" min="0" max="1" step="0.01" value="'+cross+'"><b>B</b></div><div class="mz-chips mz-center"><button data-m="cut" data-v="0">Solo A</button><button data-m="automix" class="primary">Passa all’altro da solo</button><button data-m="cut" data-v="1">Solo B</button></div><h3 class="space">Effetti</h3><div class="mz-chips">'+Object.entries(EFFECTS).map(([k,t])=>'<button data-m="effect" data-v="'+k+'" aria-pressed="'+(au.effects[k]>0)+'">'+t+"</button>").join("")+Object.entries(SHOTS).map(([k,t])=>'<button data-m="shot" data-v="'+k+'">'+t+"</button>").join("")+"</div>")+'<div class="mz-decks">'+[0,1].map(deckPanel).join("")+"</div>",
  frequenze:()=>box("Come suona adesso",'<div id="mz-verdict"></div><div class="mz-fields"><label>La musica serve per <select data-m="target">'+opt(Object.entries(TARGETS).map(([k,v])=>[k,v.name]),target)+'</select></label></div><div class="mz-chips"><button class="primary" data-m="fix">Correggi da solo</button><button data-m="unfix"'+(eq.some(Boolean)?"":" disabled")+'>Togli la correzione</button><button data-m="phone" aria-pressed="'+phone+'">Senti come da un telefono</button></div>'+
    '<details data-mk="eq"'+(slow.eq?" open":"")+'><summary>Regola le fasce a mano</summary><div class="mz-eq">'+BANDS.map((b,i)=>slide("eq",b.name,-12,12,.5,eq[i],'data-i="'+i+'"',(eq[i]>0?"+":"")+it(eq[i])+" dB")).join("")+"</div></details>")+
   box("Valuta un brano intero",'<p>Volume, equilibrio, velocità e nota più presente. Il file resta sul tuo dispositivo.</p><div class="mz-fields"><label>Brano '+sourceSelect("measure","")+'</label><label class="mz-file">oppure un file <input type="file" accept="audio/*,video/mp4" data-m="measurefile"></label></div><div id="mz-report">'+reportView()+"</div>")+
   box("Ascolta una frequenza",'<p>Tieni premuto e scorri: a sinistra i suoni gravi, a destra gli acuti.</p><div class="mz-tone" id="mz-tone" role="slider" tabindex="0" aria-label="Frequenza di prova" aria-valuemin="30" aria-valuemax="15000" aria-valuenow="440"><span id="mz-tonename">La4 · 440 Hz</span></div>'),
  tracce:()=>box("Il brano aperto",'<div class="mz-fields"><label>Titolo <input data-m="title" maxlength="60" value="'+E(au.song.title)+'"></label><label>Durata <select id="mz-long">'+opt([[30,"30 secondi"],[60,"1 minuto"],[75,"1 minuto e un quarto"],[120,"2 minuti"],[180,"3 minuti"]],75)+'</select></label></div><label class="mz-check"><input type="checkbox" id="mz-auto" checked> Fai crescere il brano da solo: inizio, pieno, respiro, finale</label><div class="mz-chips"><button class="primary" data-m="keep">Salva il brano</button><button data-m="export">Scarica l’audio (WAV)</button></div>')+
   box("Per i video dello studio",'<p>La traccia più vecchia in attesa va sotto le voci del prossimo episodio, a volume ridotto. Offri solo musica tua: un brano di altri può far bloccare il video.</p><div class="mz-chips"><button class="primary" data-m="offer">Offri il brano aperto</button></div><div id="mz-offer"></div>')+
   box("Brani salvati",songs.map((s,i)=>'<div class="line"><div class="grow"><b>'+E(s.title)+"</b><small>"+NOTES[s.root]+" "+SCALES[s.scale][0].split(/[ ,]/)[0].toLowerCase()+" · "+s.bpm+' battiti</small></div><button data-m="open" data-i="'+i+'">Apri</button><button data-m="drop" data-i="'+i+'" aria-label="Cancella '+E(s.title)+'">Cancella</button></div>').join("")||'<div class="empty">Nessun brano salvato. Crea qualcosa in Gioca o Componi e premi Salva.</div>')+
   box("Registrazioni",sounds.map(s=>'<div class="line mz-take"><div class="grow"><b>'+E(s.title)+"</b><small>"+clock(s.seconds)+'</small></div><button data-m="hear" data-i="'+s.id+'">Ascolta</button><button data-m="take" data-i="'+s.id+'">Scarica</button><button data-m="offertake" data-i="'+s.id+'">Offri</button><button data-m="erase" data-i="'+s.id+'" aria-label="Cancella '+E(s.title)+'">Cancella</button></div>').join("")||'<div class="empty">Premi Registra in alto: tutto quello che senti finisce qui.</div>','<small>Brani e registrazioni restano in questo browser</small>')
 };
 const pickSound=p=>'<select data-m="sound" data-p="'+p+'" aria-label="Suono: '+PARTS[p].name+'">'+opt(Object.entries(PARTS[p].sounds),au.song.parts[p].sound)+"</select>";
 const episodes=()=>(bridge.studio()?.episodes??[]).filter(e=>e.preview);
 const sourceSelect=(m,now,more="")=>'<select data-m="'+m+'" '+more+'><option value="">Scegli…</option><option value="ora">Il brano aperto</option><optgroup label="Basi pronte">'+opt(Object.entries(STYLES).map(([k,s])=>["base:"+k,s.name]),now)+"</optgroup>"+(songs.length?'<optgroup label="I miei brani">'+opt(songs.map((s,i)=>["mio:"+i,s.title]),now)+"</optgroup>":"")+(sounds.length?'<optgroup label="Registrazioni">'+opt(sounds.map(s=>["suono:"+s.id,s.title]),now)+"</optgroup>":"")+(episodes().length?'<optgroup label="Episodi dello studio">'+opt(episodes().map(e=>["episodio:"+e.id,e.title||"Episodio "+e.id]),now)+"</optgroup>":"")+"</select>";
 const deckPanel=i=>{const d=au.decks[i],b=board[i],D='data-d="'+i+'"';return '<section class="panel mz-deck mz-deck'+i+'"><div class="bar"><h2>Piatto '+"AB"[i]+'</h2><span class="badge" id="mz-dbpm'+i+'"></span></div><div class="mz-fields"><label>Brano '+sourceSelect("load",b.from,D)+'</label><label class="mz-file">oppure un file <input type="file" accept="audio/*" data-m="loadfile" '+D+"></label></div>"+
   '<p class="mz-name" id="mz-dname'+i+'">'+E(d.name||"Vuoto: scegli un brano")+'</p><canvas class="mz-wave" id="mz-wave'+i+'" data-m="seek" '+D+' role="img" aria-label="Forma del brano: tocca per spostarti"></canvas>'+
   '<div class="mz-platter"><div class="mz-disc" id="mz-disc'+i+'" '+D+' role="img" aria-label="Disco: trascinalo per graffiare"><i></i><b>'+"AB"[i]+'</b></div><div class="mz-main"><button class="primary" data-m="dplay" '+D+' id="mz-dplay'+i+'"></button><button data-m="sync" '+D+'>A tempo</button><button data-m="cue" '+D+">Da capo</button></div></div>"+
   slide("rate","Velocità",-30,30,.1,(d.rate-1)*100,D,rateText(d))+'<div class="grid two">'+slide("dvol","Volume",0,1,.01,b.vol,D,null)+slide("filter","Filtro",-1,1,.01,b.filter,D,filterText(b.filter))+"</div>"+
   '<details data-mk="deck'+i+'"'+(slow["deck"+i]??innerWidth>800?" open":"")+'><summary>Equalizzatore, cicli e punti</summary><div class="mz-eq3">'+["Bassi","Medi","Acuti"].map((t,k)=>slide("deq",t,-1,1,.01,b.eq[k],D+' data-i="'+k+'"',eqText(b.eq[k]))).join("")+'</div><h3>Ripeti</h3><div class="mz-chips">'+[[.5,"½"],[1,"1"],[2,"2"],[4,"4"],[8,"8"]].map(([n,t])=>'<button data-m="loop" data-v="'+n+'" '+D+' aria-pressed="'+(d.loop&&Math.abs((d.loop[1]-d.loop[0])*(d.bpm||120)/60-n)<.01||false)+'">'+t+(n===1?" battito":n<1?" battito":" battiti")+'</button>').join("")+'</div><h3>Punti da ricordare</h3><div class="mz-chips">'+d.cues.map((c,k)=>'<button data-m="hot" data-i="'+k+'" '+D+' aria-pressed="'+(c!=null)+'">'+(c==null?"Segna "+(k+1):"Vai a "+clock(c))+"</button>").join("")+'<button data-m="unhot" '+D+">Togli i punti</button></div></details></section>"};
 const rateText=d=>{const v=(d.rate-1)*100;return (v>0?"+":"")+it(v)+"%"},filterText=v=>Math.abs(v)<.04?"spento":v<0?"taglia gli acuti":"taglia i bassi",eqText=v=>Math.abs(v)<.03?"normale":v<=-.98?"spento":(v>0?"+":"")+Math.round(v*100)+"%";
 const slotNow=()=>{const p=au.song.parts[part];return p.on>=0?p.on:p.last??0};
 const notesNow=()=>au.song.parts[part].slots[slotNow()];
 const rows=()=>part==="drums"?DRUMS.map((_,i)=>i):(easy?scaleNotes(au.song.root,au.song.scale,low[part],low[part]+24):Array.from({length:25},(_,i)=>low[part]+i)).reverse();
 const KEYS=["KeyA","KeyW","KeyS","KeyE","KeyD","KeyF","KeyT","KeyG","KeyY","KeyH","KeyU","KeyJ","KeyK","KeyO","KeyL"],PLAIN=["KeyA","KeyS","KeyD","KeyF","KeyG","KeyH","KeyJ","KeyK"];
 const keyBase=()=>Math.ceil(low[part]/12)*12;
 function keys(){
  if(part==="drums")return DRUMS.map((t,i)=>'<button data-key="'+i+'">'+t+"</button>").join("");
  const base=keyBase(),all=Array.from({length:innerWidth<700?13:25},(_,i)=>base+i),black=n=>[1,3,6,8,10].includes(n%12),white=all.filter(n=>!black(n));
  return all.map(n=>{const k=white.filter(w=>w<n).length;return '<button class="'+(black(n)?"mz-black":"mz-white")+(inScale(n,au.song.root,au.song.scale)?" mz-good":"")+'" data-key="'+n+'" style="'+(black(n)?"left:calc("+k+"*100%/"+white.length+")":"")+'" aria-label="'+noteName(n)+'">'+(black(n)?"":"<span>"+(n%12===0?noteName(n):NOTES[n%12])+"</span>")+"</button>"}).join("");
 }
 function drawGrid(focus){
  const g=$("mz-grid");if(!g)return;const list=notesNow(),from=bar*BAR,r=rows();
  g.className="mz-grid mz-"+part;
  g.innerHTML=r.map((n,y)=>{const mine=list.filter(e=>e.n===n);
   return '<div role="row"><span class="mz-label'+(part!=="drums"&&n%12===au.song.root?" mz-home":"")+'" role="rowheader">'+(part==="drums"?DRUMS[n]:noteName(n))+"</span>"+Array.from({length:BAR},(_,x)=>{const s=from+x,e=mine.find(e=>s>=e.s&&s<e.s+e.l),head=e?.s===s;return '<i role="gridcell" tabindex="'+(focus?focus[0]===n&&focus[1]===x:x===0&&y===0?0:-1)+'" data-n="'+n+'" data-x="'+x+'" class="'+(e?"on"+(head?" head":""):"")+(x%4===0?" beat":"")+'" aria-label="'+(part==="drums"?DRUMS[n]:noteName(n))+", passo "+(x+1)+(e?", acceso":"")+'"></i>'}).join("")+"</div>"}).join("").replaceAll('tabindex="true"','tabindex="0"').replaceAll('tabindex="false"','tabindex="-1"');
  if(focus)g.querySelector('[data-n="'+focus[0]+'"][data-x="'+focus[1]+'"]')?.focus({preventScroll:true});
 }
 const remember=()=>{undo.push(JSON.stringify([part,au.song]));if(undo.length>40)undo.shift();const b=body.querySelector('[data-m=undo]');if(b)b.disabled=false};
 const toggle=(n,s)=>{const list=notesNow(),i=list.findIndex(e=>e.n===n&&s>=e.s&&s<e.s+e.l);remember();if(i>=0){list.splice(i,1);return null}const e={s,n,l:1,v:.8};list.push(e);au.note(part,n,.25);return e};
 const press=n=>{au.note(part,n,part==="drums"?.1:.45);const k=body.querySelector('[data-key="'+n+'"]');k?.classList.add("down");setTimeout(()=>k?.classList.remove("down"),160);
  if(armed&&au.playing){const beat=au.beatNow(),s=((Math.round(beat*4)%STEPS)+STEPS)%STEPS,list=notesNow();if(!list.some(e=>e.n===n&&e.s===s)){remember();list.push({s,n,l:part==="drums"?1:Math.min(2,STEPS-s),v:.8});keep();if(Math.floor(s/BAR)===bar)drawGrid()}}};
 function draw(){
  slow.eq=body.querySelector('[data-mk=eq]')?.open??slow.eq;for(const i of [0,1])slow["deck"+i]=body.querySelector('[data-mk=deck'+i+']')?.open??slow["deck"+i];
  root.querySelectorAll("[data-tab]").forEach(b=>b.setAttribute("aria-selected",b.dataset.tab===tab));
  body.innerHTML=pages[tab]();drawGrid();marks();lastStep=-1;
  if(tab==="frequenze"){verdictAt=0;showVerdict()}
  if(tab==="tracce"){showOffered();if(!offered)readOffered()}
  if(tab==="dj")for(const i of [0,1]){waveform(i);if(!au.decks[i].name&&!board[i].from)load(i,"base:"+["notte","festa"][i])}
 }
 // Ciò che cambia spesso si aggiorna senza ridisegnare la pagina.
 function marks(){
  const s=au.song,rec=!!recordAt;
  const discs=au.decks.filter(d=>d.playing).map(d=>d.name),only=discs.length&&!au.playing;
  $("mz-title").textContent=only?discs.join(" + "):s.title;$("mz-sub").textContent=only?"Dai piatti":au.playing?discs.length?"Insieme ai piatti":"In riproduzione":"Premi Suona per iniziare";
  $("mz-play").innerHTML=au.playing?"Ferma":"Suona";$("mz-play").setAttribute("aria-pressed",au.playing);$("mz-bpm").textContent=s.bpm;
  $("mz-rec").setAttribute("aria-pressed",rec);if(!rec)$("mz-rec").textContent="Registra";
  body.querySelectorAll("[data-m=slot]").forEach(b=>{const {p,i}=b.dataset,wait=au.want[p];b.classList.toggle("on",s.parts[p].on===+i);b.classList.toggle("wait",wait===+i||wait===-1&&s.parts[p].on===+i);b.setAttribute("aria-pressed",s.parts[p].on===+i)});
  body.querySelectorAll("[data-m=style]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.v===s.style));
  for(const i of [0,1]){const d=au.decks[i];if($("mz-dplay"+i)){$("mz-dplay"+i).textContent=d.playing?"Ferma":"Suona";$("mz-dbpm"+i).textContent=d.bpm?it(d.bpm*d.rate)+" battiti":"battiti non trovati"}}
  mini();
 }
 let chip;
 function mini(){
  if(!chip){chip=document.createElement("div");chip.className="mz-mini";chip.innerHTML='<a href="#music">Musica in corso</a><button data-m="hush">Ferma</button>';document.body.append(chip);chip.querySelector("button").onclick=()=>{au.silence();marks()}}
  chip.hidden=visible||!au.live;
 }
 au.on((k,i)=>{if(k==="deck"&&tab==="dj")marks();else marks();loopFrame()});
 // --- Audio dei piatti e delle misure ------------------------------------------------------------------------------
 async function makeAudio(seconds,auto){return renderSong(au.song,seconds,{auto})}
 async function decode(bytes){const b=await au.ctx.decodeAudioData(bytes);if(b.duration>LONGEST)throw Error("long");return b}
 async function open(from){
  const [kind,id]=from.split(":");
  if(kind==="base"||kind==="mio"||kind==="ora"){const s=kind==="base"?ready(id):kind==="mio"?songs[+id]:au.song;return {b:await renderSong(s,96,{tail:false,auto:true,rate:au.ctx.sampleRate}),name:s.title,bpm:s.bpm,first:0}}
  if(kind==="suono"){const s=sounds.find(x=>x.id===+id);const b=await decode(await s.blob.arrayBuffer());return {b,name:s.title,...(s.bpm?{bpm:s.bpm,first:s.first??0}:beat(b))}}
  const text=await (await bridge.request("/api/studio?episode="+id+"&name=preview")).text(),b=await decode(Uint8Array.from(atob(text),c=>c.charCodeAt(0)).buffer);return {b,name:episodes().find(e=>e.id===+id)?.title||"Episodio "+id,...beat(b)};
 }
 const beat=b=>findBeat(channels(b),b.sampleRate)??{bpm:null,first:0};
 const fromFile=async f=>{const b=await decode(await f.arrayBuffer());return {b,name:f.name.replace(/\.[^.]+$/,""),...beat(b)}};
 const failed=e=>tell(e.message==="long"?"Il brano supera i 10 minuti: scegline uno più corto.":"Questo brano non si apre. Prova un altro file, per esempio MP3 o WAV.");
 const tickets=[0,0];
 async function load(i,from,file){
  const mine=++tickets[i];board[i].from=file?"":from;const name=$("mz-dname"+i);if(name)name.textContent="Preparo il brano…";
  try{const x=await(file?fromFile(file):open(from));if(mine!==tickets[i])return;au.decks[i].load(x.b,x)}catch(e){if(mine!==tickets[i])return;board[i].from="-";failed(e)}
  if(tab==="dj")draw();
 }
 function waveform(i){
  const c=$("mz-wave"+i),d=au.decks[i];if(!c?.clientWidth)return;const r=Math.min(2,devicePixelRatio||1),w=c.clientWidth,h=c.clientHeight;if(c.width!==Math.round(w*r)){c.width=Math.round(w*r);c.height=Math.round(h*r)}
  const g=c.getContext("2d");g.setTransform(r,0,0,r,0,0);g.clearRect(0,0,w,h);if(!d.peaks)return;
  const at=d.now()/d.seconds,n=Math.floor(w/3);
  if(d.loop){g.fillStyle="#ffc35c44";g.fillRect(d.loop[0]/d.seconds*w,0,Math.max(2,(d.loop[1]-d.loop[0])/d.seconds*w),h)}
  for(let k=0;k<n;k++){const p=d.peaks[Math.floor(k/n*d.peaks.length)],tall=Math.max(2,p*h*.92);g.fillStyle=k/n<at?i?"#45cbb8":"#ff9a3d":"#6a5893";g.fillRect(k*3,(h-tall)/2,2,tall)}
  d.cues.forEach((x,k)=>{if(x==null)return;g.fillStyle="#fff3e0";g.fillRect(x/d.seconds*w,0,2,h);g.font="700 11px sans-serif";g.fillText(k+1,x/d.seconds*w+4,11)});
  g.fillStyle="#fff";g.fillRect(at*w-1,0,2,h);
 }
 // --- Tracce per lo studio -----------------------------------------------------------------------------------------
 let offered=null;
 const ask=async x=>(await bridge.request("/api/tracks",x?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(x)}:{})).json();
 async function readOffered(){try{offered=(await ask()).tracks}catch{offered=undefined}showOffered();if(offered===undefined)offered=null}
 function showOffered(){
  const el=$("mz-offer");if(!el)return;const states={waiting:["In attesa","warn"],used:["Usata","ok"],refused:["Non leggibile","bad"]};
  el.innerHTML=offered===null?'<div class="empty">Lettura in corso…</div>':offered===undefined?'<div class="empty">Lettura non riuscita. Riapri questa pagina per riprovare.</div>':offered.map(t=>'<div class="line"><div class="grow"><b>'+E(t.title)+"</b><small>"+clock(t.seconds)+(t.episode?" · episodio "+t.episode:"")+'</small></div><span class="badge '+states[t.state][1]+'">'+states[t.state][0]+"</span>"+(t.state==="used"?"":'<button data-m="withdraw" data-i="'+t.id+'">Togli</button>')+"</div>").join("")||'<div class="empty">Nessuna traccia offerta: lo studio usa la sua musica.</div>';
 }
 async function give(b,title,bpm,make){
  if(busy)return;busy="x";const was=b.textContent;b.disabled=true;b.textContent="Preparo…";let id;
  try{
   let a=await make();
   // Un episodio dura al massimo due minuti: il resto non servirebbe. La forma è sempre stereo a 48 kHz.
   const c=new OfflineAudioContext(2,Math.round(Math.min(120,a.duration)*48000),48000),s=c.createBufferSource(),g=c.createGain(),end=c.length/48000;s.buffer=a;s.connect(g).connect(c.destination);if(a.duration>120){g.gain.setValueAtTime(1,end-3);g.gain.linearRampToValueAtTime(0,end)}s.start();a=await c.startRendering();
   if(a.duration<10)return tell("Troppo corta: servono almeno 10 secondi.");
   let bytes=await opus(channels(a)).catch(()=>null);
   if(!bytes){const small=new OfflineAudioContext(1,Math.round(Math.min(105,a.duration)*24000),24000),x=small.createBufferSource();x.buffer=a;x.connect(small.destination);x.start();a=await small.startRendering();bytes=new Uint8Array(wav(channels(a),24000))}
   const data=base64(bytes),parts=Math.ceil(data.length/900000);
   ({id}=await ask({title,bpm,seconds:Math.round(a.duration*10)/10,parts}));
   for(let part=0;part<parts;part++){b.textContent="Invio "+Math.round((part+1)/parts*100)+"%";await ask({id,part,data:data.slice(part*900000,(part+1)*900000)})}
   id=null;await readOffered();tell("Offerta allo studio: "+title+".");
  }catch(e){if(id)ask({id,remove:true}).catch(()=>{});tell(e.message==="409"?"Ci sono già 5 tracce in attesa: togline una.":e.message==="long"?"La registrazione supera i 10 minuti.":"Traccia non inviata. Riprova.")}
  finally{busy="";if(b.isConnected){b.disabled=false;b.textContent=was}}
 }
 // --- Frequenze ----------------------------------------------------------------------------------------------------
 const bins=new Float32Array(au.seen.frequencyBinCount),power=new Float64Array(bins.length);
 function listen(){
  if(!au.live)return;au.seen.getFloatFrequencyData(bins);average??=new Float64Array(bins.length);let sum=0;
  for(let i=0;i<bins.length;i++){power[i]=10**(Math.max(-140,bins[i])/10);sum+=power[i]}
  if(sum>1e-8){const k=listen.n<150?1/++listen.n:1/150;for(let i=0;i<bins.length;i++)average[i]+=(power[i]-average[i])*k}
 }
 listen.n=0;const fresh=()=>{average=null;listen.n=0;verdict=null};
 function scale(v){return '<div class="mz-bands">'+v.bands.map(b=>'<div class="mz-band '+(b.state==="ok"?"fine":b.state)+'"><b>'+b.name+"<small>"+b.from+"–"+it(b.to)+' Hz</small></b><div class="mz-needle" role="img" aria-label="'+(b.delta>0?"+":"")+it(b.delta)+' dB rispetto al riferimento"><i style="left:'+Math.max(3,Math.min(97,50+b.delta*3))+'%"></i></div><span class="badge '+(b.state==="ok"?"ok":"warn")+'">'+(b.state==="ok"?"Bene":b.state==="much"?"Troppo":"Poco")+"</span><small>"+(b.state==="ok"?b.what:b[b.state])+"</small></div>").join("")+"</div>"}
 const verdictView=v=>'<div class="mz-score"><strong>'+v.score+'<small>/100</small></strong><div><h3>'+v.head+"</h3><p>"+(v.wrong[0]?v.wrong[0].name+": "+v.wrong[0][v.wrong[0].state].charAt(0).toLowerCase()+v.wrong[0][v.wrong[0].state].slice(1):"Nessuna fascia copre le altre.")+"</p></div></div>"+scale(v);
 function showVerdict(){
  const el=$("mz-verdict");if(!el)return;
  verdict=average&&listen.n>40?judge(bandLevels(average,au.ctx.sampleRate/au.seen.fftSize),target):null;
  el.innerHTML=verdict?verdictView(verdict):'<div class="empty">'+(au.live?"Ascolto…":"Fai suonare qualcosa: qui vedi quali frequenze sono troppo forti e quali mancano.")+"</div>";
  const b=body.querySelector("[data-m=fix]");if(b)b.disabled=!verdict?.wrong.length;
 }
 const strongest=(p,width)=>{let best=0,top=0;for(let i=Math.ceil(60/width);i<Math.min(p.length,2000/width);i++){const v=p[i]*i;if(v>top){top=v;best=i}}const [a,b,c]=[p[best-1],p[best],p[best+1]].map(x=>Math.log(x+1e-20));return best?(best+(a-c)/(2*(a-2*b+c)||1))*width:null};
 function measure({b,name,bpm}){const ch=channels(b),p=spectrum(ch),width=b.sampleRate/8192;return {name,bpm,seconds:b.duration,lufs:loudness(ch,b.sampleRate),peak:20*Math.log10(peakOf(ch)||1e-6),same:likeness(ch),note:strongest(p,width),levels:bandLevels(p,width)}}
 function reportView(){
  if(!report)return "";if(typeof report==="string")return '<div class="empty">'+report+"</div>";
  const r=report,v=judge(r.levels,target);if(!v||r.lufs==null)return '<div class="empty">Questo brano è quasi silenzioso.</div>';
  const loud=r.lufs<-17?"Basso: nei video si sentirebbe poco.":r.lufs>-12?"Molto alto: YouTube lo abbassa da solo.":"Giusto per i video.";
  return '<h3 class="space">'+E(r.name)+'</h3><div class="usage"><div><small>Volume percepito</small><b>'+it(r.lufs)+" LUFS</b><small>"+loud+'</small></div><div><small>Picco</small><b>'+it(r.peak)+" dB</b><small>"+(r.peak>-.3?"Al limite: può gracchiare.":"C’è margine.")+'</small></div><div><small>Velocità stimata</small><b>'+(r.bpm?it(r.bpm):"—")+'</b><small>battiti al minuto</small></div><div><small>Nota più presente</small><b>'+(r.note?noteName(Math.round(midiOf(r.note))):"—")+"</b><small>"+(r.note?it(r.note)+" Hz":"")+'</small></div><div><small>Da un solo altoparlante</small><b>'+(r.same<0?"Perde suono":r.same<.3?"Cambia un po’":"Regge")+'</b><small>'+clock(r.seconds)+" di durata</small></div></div>"+verdictView(v);
 }
 async function measureThis(from,file){
  report="Misuro il brano…";const show=()=>{const x=$("mz-report");if(x)x.innerHTML=reportView()};show();await new Promise(r=>setTimeout(r,30));
  try{report=measure(await(file?fromFile(file):open(from)))}catch(e){report=null;failed(e)}show();
 }
 const setEq=g=>{eq=g;au.equal(eq);fresh()};
 // --- Comandi ------------------------------------------------------------------------------------------------------
 const beatsOf=(d,n)=>{const spb=60/(d.bpm||120),k=(d.now()-d.first)/spb,from=d.first+(n<1?Math.floor(k/n)*n:Math.floor(k+.02))*spb;return [Math.max(0,from),Math.max(0,from)+n*spb]};
 const setCross=v=>{cross=v;au.crossfade(v);const x=body.querySelector("[data-m=cross]");if(x)x.value=v};
 function automix(){
  const from=cross<.5?0:1,to=1-from,a=au.decks[from],b=au.decks[to];if(fading)return;
  if(!b.name)return tell("Metti un brano sul piatto "+"AB"[to]+".");
  if(a.playing){if(!au.sync(to))b.play()}else b.play();
  const start=au.ctx.currentTime,seconds=a.playing?16*60/au.tempo():.6;
  fading=setInterval(()=>{const k=Math.min(1,(au.ctx.currentTime-start)/seconds);setCross(from?1-k:k);if(k===1){clearInterval(fading);fading=null;a.stop()}},50);marks();
 }
 const setSong=s=>{au.setSong(s);undo=[];keep();fresh();draw()};
 const actions={
  play(){au.playing?au.stop():au.play()},hush(){au.silence()},
  slower(){tempo(-2)},faster(){tempo(2)},
  style(b){const was=au.playing;setSong(ready(b.dataset.v));if(!was)au.play()},
  surprise(){setSong(surprise(crypto.getRandomValues(new Uint32Array(1))[0]%1e6));if(!au.playing)au.play()},
  slot(b){au.choose(b.dataset.p,!au.playing&&au.song.parts[b.dataset.p].on===+b.dataset.i?-1:+b.dataset.i);if(!au.playing)au.play();keep()},
  effect(b){const k=b.dataset.v;au.effect(k,au.effects[k]?0:.7);b.setAttribute("aria-pressed",au.effects[k]>0)},shot(b){au.shot(b.dataset.v)},
  part(b){part=b.dataset.v;draw()},bar(b){bar=+b.dataset.v;draw()},
  octave(b){const v=low[part]+ +b.dataset.v;if(v<24||v+24>108)return tell("Non ci sono altre note da questa parte.");low[part]=v;draw()},
  undo(){const x=undo.pop();if(!x)return;const [p,s]=JSON.parse(x),left=undo;part=p;au.setSong(s);undo=left;keep();draw()},
  copybar(){remember();const list=notesNow(),mine=list.filter(e=>Math.floor(e.s/BAR)===bar);au.song.parts[part].slots[slotNow()]=[0,1,2,3].flatMap(b=>mine.map(e=>({...e,s:e.s%BAR+b*BAR,l:Math.min(e.l,BAR-e.s%BAR)})));keep();drawGrid();tell("Copiata in tutte le battute.")},
  clear(){remember();au.song.parts[part].slots[slotNow()]=[];keep();drawGrid()},
  arm(){armed=!armed;if(armed&&!au.playing)au.play();draw()},
  keep(){const s=JSON.parse(JSON.stringify(au.song)),i=songs.findIndex(x=>x.title===s.title);if(i>=0)songs[i]=s;else songs.unshift(s);if(keepSongs())tell((i>=0?"Aggiornato: ":"Salvato: ")+s.title+". Lo trovi in Le mie tracce.");if(tab==="tracce")draw()},
  open(b){setSong(cleanSong(songs[+b.dataset.i]));if(!au.playing)au.play()},drop(b){songs.splice(+b.dataset.i,1);keepSongs();draw()},
  async export(b){if(busy)return;busy="x";b.disabled=true;b.textContent="Preparo l’audio…";try{const a=await makeAudio(+$("mz-long").value,$("mz-auto").checked);save(new Blob([wav(channels(a),a.sampleRate)],{type:"audio/wav"}),au.song.title+".wav");tell("Audio pronto: "+clock(a.duration)+".")}catch{tell("Audio non riuscito. Riprova con una durata più breve.")}busy="";if(b.isConnected){b.disabled=false;b.textContent="Scarica l’audio (WAV)"}},
  dplay(b){const d=au.decks[b.dataset.d];if(!d.name)return tell("Scegli prima un brano.");d.playing?d.stop():d.play();marks()},
  cue(b){const d=au.decks[b.dataset.d];d.seek(d.first)},
  sync(b){const i=+b.dataset.d;if(!au.sync(i))tell("Fai suonare l’altro piatto, poi premi A tempo.");else{const r=body.querySelector('[data-m=rate][data-d="'+i+'"]');r.value=(au.decks[i].rate-1)*100;r.parentElement.querySelector("output").textContent=rateText(au.decks[i]);marks()}},
  loop(b){const d=au.decks[b.dataset.d],on=b.getAttribute("aria-pressed")==="true";if(!d.name)return;d.setLoop(...(on?[0,0]:beatsOf(d,+b.dataset.v)));body.querySelectorAll('[data-m=loop][data-d="'+b.dataset.d+'"]').forEach(x=>x.setAttribute("aria-pressed",!on&&x===b))},
  hot(b){const d=au.decks[b.dataset.d],k=+b.dataset.i;if(!d.name)return;if(d.cues[k]==null){d.cues[k]=d.now();b.textContent="Vai a "+clock(d.cues[k]);b.setAttribute("aria-pressed",true)}else d.seek(d.cues[k])},
  unhot(b){au.decks[b.dataset.d].cues=[null,null,null,null];draw()},
  cut(b){clearInterval(fading);fading=null;setCross(+b.dataset.v)},automix,
  fix(){if(verdict?.wrong.length){setEq(eq.map((v,i)=>Math.max(-12,Math.min(12,Math.round((v+correction(verdict,target)[i])*2)/2))));draw();tell("Corretto. Riascolto e rimisuro.")}},
  unfix(){setEq(Array(7).fill(0));draw()},phone(b){phone=!phone;au.phone(phone);b.setAttribute("aria-pressed",phone)},
  async record(){
   if(!recordAt){if(!au.record())return tell("Questo browser non può registrare. Usa Scarica l’audio in Le mie tracce.");recordAt=au.ctx.currentTime;marks();loopFrame();return}
   const seconds=au.ctx.currentTime-recordAt;recordAt=0;marks();const blob=await au.cutRecord();if(!blob||seconds<.5)return;
   const row={id:Date.now(),title:"Registrazione del "+new Date().toLocaleString("it-IT",{day:"numeric",month:"long",hour:"2-digit",minute:"2-digit"}),seconds,blob};
   try{await store("readwrite",s=>s.put(row));sounds.unshift(row);tell("Registrazione salvata in Le mie tracce.")}catch{save(blob,row.title+(blob.type.includes("mp4")?".m4a":".webm"));tell("Spazio finito in questo browser: ho scaricato la registrazione.")}
   if(tab==="tracce")draw();
  },
  hear(b){const s=sounds.find(x=>x.id===+b.dataset.i),line=b.closest(".line");if(line.querySelector("audio"))return;const a=document.createElement("audio");a.controls=true;a.src=URL.createObjectURL(s.blob);line.append(a);a.play().catch(()=>{})},
  offer(b){return give(b,au.song.title,au.song.bpm,()=>makeAudio(Math.min(120,+$("mz-long").value),$("mz-auto").checked))},
  offertake(b){const s=sounds.find(x=>x.id===+b.dataset.i);return give(b,s.title,null,async()=>decode(await s.blob.arrayBuffer()))},
  async withdraw(b){try{offered=(await ask({id:+b.dataset.i,remove:true})).tracks}catch{tell("Traccia non tolta. Riprova.")}showOffered()},
  async take(b){const s=sounds.find(x=>x.id===+b.dataset.i);try{const a=await decode(await s.blob.arrayBuffer());save(new Blob([wav(channels(a),a.sampleRate)],{type:"audio/wav"}),s.title+".wav")}catch{save(s.blob,s.title+(s.blob.type.includes("mp4")?".m4a":".webm"))}},
  async erase(b){const id=+b.dataset.i;await store("readwrite",s=>s.delete(id)).catch(()=>{});sounds=sounds.filter(s=>s.id!==id);draw()}
 };
 const tempo=n=>{au.song.bpm=Math.max(50,Math.min(190,au.song.bpm+n));au.retime();keep();marks()};
 const changes={
  volume(e){volume=+e.value;au.volume(volume)},level(e){au.song.parts[e.dataset.p].vol=+e.value;au.levels();keep()},cross(e){clearInterval(fading);fading=null;setCross(+e.value)},
  dvol(e){board[e.dataset.d].vol=+e.value;au.decks[e.dataset.d].volume(+e.value)},
  filter(e){const v=Math.abs(e.value)<.04?0:+e.value;board[e.dataset.d].filter=v;au.decks[e.dataset.d].filter(v);out(e,filterText(v))},
  deq(e){const v=+e.value,{d,i}=e.dataset;board[d].eq[i]=v;au.decks[d].eq(+i,v);out(e,eqText(v))},
  rate(e){const d=au.decks[e.dataset.d];d.setRate(1+e.value/100);out(e,rateText(d));marks()},
  eq(e){const g=[...eq];g[e.dataset.i]=+e.value;setEq(g);out(e,(e.value>0?"+":"")+it(e.value)+" dB");body.querySelector("[data-m=unfix]").disabled=!eq.some(Boolean)},
  title(e){au.song.title=e.value.trim()||"Senza titolo";keep();marks()}
 };
 const out=(e,t)=>{e.parentElement.querySelector("output").textContent=t};
 const chosen={
  sound(e){au.song.parts[e.dataset.p].sound=e.value;keep();if(!au.playing)au.note(e.dataset.p,e.dataset.p==="drums"?1:e.dataset.p==="bass"?40:69,.4)},
  edit(e){const p=au.song.parts[part];p.on=+e.value;delete au.want[part];keep();draw()},
  root(e){remember();const left=undo;au.setSong(setKey(au.song,+e.value,au.song.scale));undo=left;keep();draw()},scale(e){remember();const left=undo;au.setSong(setKey(au.song,au.song.root,e.value));undo=left;keep();draw()},
  easy(e){easy=e.checked;drawGrid()},target(e){target=e.value;showVerdict();const x=$("mz-report");if(x)x.innerHTML=reportView()},
  load(e){if(e.value)load(+e.dataset.d,e.value)},loadfile(e){if(e.files[0])load(+e.dataset.d,"",e.files[0])},
  measure(e){if(e.value)measureThis(e.value)},measurefile(e){if(e.files[0])measureThis("",e.files[0])}
 };
 root.addEventListener("click",e=>{const t=e.target.closest("[data-tab]");if(t){tab=t.dataset.tab;draw();loopFrame();return}const b=e.target.closest("button[data-m]");if(b&&!b.disabled){au.wake();actions[b.dataset.m]?.(b)}});
 root.addEventListener("input",e=>changes[e.target.dataset.m]?.(e.target));
 root.addEventListener("change",e=>chosen[e.target.dataset.m]?.(e.target));
 // Griglia, tastiera, dischi e prova delle frequenze: dito, mouse e tastiera.
 const toneAt=e=>{const r=$("mz-tone").getBoundingClientRect(),k=Math.max(0,Math.min(1,(e.clientX-r.left)/r.width));toneTo(30*500**k)};
 const toneTo=f=>{au.startTone(f);$("mz-tonename").textContent=noteName(Math.round(midiOf(f)))+" · "+it(f,0)+" Hz · "+(BANDS.find(b=>f<b.to)??BANDS.at(-1)).name;$("mz-tone").style.setProperty("--at",Math.log(f/30)/Math.log(500)*100+"%");$("mz-tone").setAttribute("aria-valuenow",Math.round(f))};
 const angle=(e,el)=>{const r=el.getBoundingClientRect();return Math.atan2(e.clientY-r.top-r.height/2,e.clientX-r.left-r.width/2)};
 root.addEventListener("pointerdown",e=>{
  const cell=e.target.closest(".mz-grid i"),key=e.target.closest("[data-key]"),disc=e.target.closest(".mz-disc"),tone=e.target.closest("#mz-tone"),wave=e.target.closest(".mz-wave");
  if(cell||key||disc||tone||wave)au.wake();
  if(cell){const n=+cell.dataset.n,s=bar*BAR+ +cell.dataset.x,made=toggle(n,s);$("mz-grid").setPointerCapture(e.pointerId);drag={kind:"grid",id:e.pointerId,n,made,on:!!made};drawGrid()}
  else if(key)press(+key.dataset.key);
  else if(disc){const d=au.decks[disc.dataset.d];if(!d.name)return;disc.setPointerCapture(e.pointerId);const pos=d.now();d.hold(pos);drag={kind:"disc",id:e.pointerId,d,disc,pos,was:angle(e,disc)}}
  else if(tone){tone.setPointerCapture(e.pointerId);drag={kind:"tone",id:e.pointerId};toneAt(e)}
  else if(wave){const d=au.decks[wave.dataset.d],r=wave.getBoundingClientRect();if(d.name)d.seek((e.clientX-r.left)/r.width*d.seconds)}
  if(drag)loopFrame();
 });
 root.addEventListener("pointermove",e=>{
  if(!drag||drag.id!==e.pointerId)return;
  if(drag.kind==="tone")toneAt(e);
  if(drag.kind==="disc"){const a=angle(e,drag.disc);let t=a-drag.was;if(t>Math.PI)t-=2*Math.PI;if(t<-Math.PI)t+=2*Math.PI;drag.was=a;drag.pos=Math.max(0,Math.min(drag.d.seconds,drag.pos+t/(2*Math.PI)*1.8));drag.d.hold(drag.pos)}
  if(drag.kind==="grid"){
   const c=document.elementFromPoint(e.clientX,e.clientY)?.closest?.(".mz-grid i");if(!c)return;const s=bar*BAR+ +c.dataset.x,n=+c.dataset.n,list=notesNow();
   if(part==="drums"){const i=list.findIndex(x=>x.n===n&&x.s===s);if(n!==drag.n)return;if(drag.on&&i<0){list.push({s,n,l:1,v:.8});drawGrid()}if(!drag.on&&i>=0){list.splice(i,1);drawGrid()}return}
   if(drag.made&&s>=drag.made.s){const next=Math.min(STEPS,...list.filter(x=>x!==drag.made&&x.n===drag.n&&x.s>drag.made.s).map(x=>x.s)),l=Math.min(next,s+1)-drag.made.s;if(l!==drag.made.l){drag.made.l=l;drawGrid()}}
  }
 });
 const release=e=>{
  if(!drag||drag.id!==e.pointerId)return;const x=drag;drag=null;
  if(x.kind==="tone")au.stopTone();if(x.kind==="disc")x.d.hold(null);
  if(x.kind==="grid"){if(e.type==="pointercancel"){const last=undo.pop();if(last){const left=undo;au.setSong(JSON.parse(last)[1]);undo=left}drawGrid()}keep()}
 };
 for(const t of ["pointerup","pointercancel"])window.addEventListener(t,release);
 const typing=e=>e.ctrlKey||e.metaKey||e.altKey||/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)&&e.target.type!=="range"&&e.target.type!=="checkbox";
 const held=new Set();
 document.addEventListener("keydown",e=>{
  if(!visible||typing(e))return;const cell=e.target.closest?.(".mz-grid i");
  if(cell&&/^(Arrow|Enter| )/.test(e.key)){
   e.preventDefault();const r=rows(),y=r.indexOf(+cell.dataset.n),x=+cell.dataset.x;
   if(e.key.startsWith("Arrow")){const ny=Math.max(0,Math.min(r.length-1,y+(e.key==="ArrowDown")-(e.key==="ArrowUp"))),nx=Math.max(0,Math.min(BAR-1,x+(e.key==="ArrowRight")-(e.key==="ArrowLeft")));cell.tabIndex=-1;const to=$("mz-grid").querySelector('[data-n="'+r[ny]+'"][data-x="'+nx+'"]');to.tabIndex=0;to.focus()}
   else{toggle(r[y],bar*BAR+x);keep();drawGrid([r[y],x])}return;
  }
  if(e.target.id==="mz-tone"&&/^Arrow(Left|Right)$/.test(e.key)){e.preventDefault();toneTo(Math.max(30,Math.min(15000,+e.target.getAttribute("aria-valuenow")*(e.key==="ArrowRight"?1.0595:.9439))));return}
  if(e.key==="Enter"&&e.target.dataset?.key){press(+e.target.dataset.key);return}
  if(e.code==="Space"&&!/^(BUTTON|A|SUMMARY)$/.test(e.target.tagName)){e.preventDefault();actions.play();return}
  if(tab!=="componi"||e.repeat||held.has(e.code))return;const i=(part==="drums"?PLAIN:KEYS).indexOf(e.code);if(i<0)return;held.add(e.code);au.wake();press(part==="drums"?i:keyBase()+i);
 });
 document.addEventListener("keyup",e=>{held.delete(e.code);if(e.target.id==="mz-tone")au.stopTone()});
 document.addEventListener("visibilitychange",()=>{if(document.hidden&&au.playing)au.tick();else loopFrame()});
 // --- Fotogrammi ---------------------------------------------------------------------------------------------------
 let last=0,quiet=0;
 function paint(now){
  frame=0;if(!visible||document.hidden){mini();return}
  const still=!bridge.moving();
  if(still&&now-last<100){again();return}last=now;
  const b=au.beatNow(),step=au.stepNow();
  drawSky($("mz-sky"),{analyser:au.seen,rate:au.ctx.sampleRate,beat:b,loop:b==null?null:(b/16)%1,still});
  if(step!==lastStep){lastStep=step;const g=$("mz-grid");if(g){g.querySelectorAll("i.now").forEach(x=>x.classList.remove("now"));if(step>=0&&Math.floor(step/BAR)===bar)g.querySelectorAll('i[data-x="'+step%BAR+'"]').forEach(x=>x.classList.add("now"))}}
  if(tab==="dj")for(const i of [0,1]){waveform(i);const d=$("mz-disc"+i);if(d)d.style.transform="rotate("+(au.decks[i].now()/1.8%1)*360+"deg)"}
  listen();if(tab==="frequenze"&&now-verdictAt>700){verdictAt=now;showVerdict()}
  if(recordAt){const s=au.ctx.currentTime-recordAt;$("mz-rec").textContent="Ferma "+clock(s);if(s>LONGEST)actions.record()}
  quiet=au.live||drag||recordAt?0:quiet+1;if(quiet<120)again();
 }
 function loopFrame(){quiet=0;if(!frame)frame=requestAnimationFrame(paint)}
 // paint azzera "quiet" solo da qui: quando nulla suona, dopo due secondi il disegno si ferma e il telefono riposa.
 const again=()=>{if(!frame)frame=requestAnimationFrame(paint)};
 // --- Gli agenti, mentre suoni --------------------------------------------------------------------------------------
 function update(){
  const s=bridge.studio(),el=$("mz-agents");if(!s?.available){el.textContent="";return}
  const name=id=>s.roles.find(r=>r.id===id)?.name??id,x=s.doing,done=s.training[0],ep=s.episodes[0];
  const key=[done?.id,...s.episodes.map(e=>e.id+e.stage)].join();
  if(told&&key!==told){news=s.episodes.find(e=>e.stage==="ready"&&!told.includes(e.id+"ready"))?"Episodio pronto da guardare!":done&&!told.startsWith(done.id+",")?name(done.role)+" ha finito "+(done.kind==="study"?"di studiare":"la prova pratica")+(done.last_mark!=null?": voto "+it(done.last_mark):"")+".":ep?"L’episodio "+ep.id+" è andato avanti di un passo.":null;clearTimeout(newsTimer);newsTimer=setTimeout(()=>{news=null;update()},45000)}
  told=key;
  const text=news??(x?name(x.role)+" "+({practice:"si sta allenando",study:"sta studiando"}[x.kind]??"è al lavoro")+(x.episode?" sull’episodio "+x.episode:"")+", intanto suona pure.":"Gli agenti sono in pausa fra un turno e l’altro.");
  el.classList.toggle("news",!!news);if(el.textContent!==text)el.textContent=text;
 }
 addEventListener("resize",()=>loopFrame());
 draw();loopFrame();update();
 return {update,show(on){visible=on;mini();if(on){marks();loopFrame()}},stop(){au.silence();if(recordAt){recordAt=0;au.cutRecord()}marks()},au};
}
