// Note, scale, basi, misure del suono. Solo calcoli: nessun suono e nessuna pagina, così si provano anche con Node.
export const NOTES=["Do","Do♯","Re","Re♯","Mi","Fa","Fa♯","Sol","Sol♯","La","La♯","Si"];
export const LETTERS=["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"];
export const noteName=m=>NOTES[(m%12+12)%12]+(Math.floor(m/12)-1);
export const hz=m=>440*2**((m-69)/12);
export const midiOf=f=>69+12*Math.log2(f/440);
export const SCALES={
 minore:["Minore, malinconica",[0,2,3,5,7,8,10]],maggiore:["Maggiore, allegra",[0,2,4,5,7,9,11]],
 pentaminore:["Pentatonica minore, facile",[0,3,5,7,10]],pentamaggiore:["Pentatonica maggiore, facile",[0,2,4,7,9]],
 giapponese:["Giapponese (hirajoshi)",[0,2,3,7,8]],dorica:["Dorica, notturna",[0,2,3,5,7,9,10]],
 lidia:["Lidia, sognante",[0,2,4,6,7,9,11]],armonica:["Minore armonica, tesa",[0,2,3,5,7,8,11]],blues:["Blues",[0,3,5,6,7,10]]};
export const STEPS=64,BAR=16;
export const PARTS={
 drums:{name:"Batteria",slots:["Leggera","Piena","Spezzata","Rullata"],sounds:{morbida:"Morbida",elettronica:"Elettronica",taiko:"Tamburi giapponesi"}},
 bass:{name:"Basso",slots:["Lungo","A passi","A salti","Di corsa"],sounds:{caldo:"Caldo",profondo:"Profondo",acido:"Acido",pizzicato:"Pizzicato"}},
 chords:{name:"Accordi",slots:["Distesi","A colpi","A onde","Arpeggio"],sounds:{piano:"Pianoforte",nuvola:"Nuvola",synth:"Synth anni 80",koto:"Koto"}},
 lead:{name:"Melodia",slots:["Canto","Domanda","Carillon","Volo"],sounds:{campane:"Campanelle",flauto:"Flauto",koto:"Koto",synth:"Synth",gioco:"Videogioco",piano:"Pianoforte"}}};
export const DRUMS=["Cassa","Rullante","Battimani","Piatto chiuso","Piatto aperto","Tamburo","Shaker","Campanella"];
export const STYLES={
 notte:{name:"Notte di neon",mood:"In corsa per la città",bpm:104,root:9,scale:"minore",swing:0,prog:[0,5,2,6],sounds:["elettronica","caldo","synth","campane"],on:[1,1,0,0]},
 pioggia:{name:"Pioggia sul vetro",mood:"Calma, da studio",bpm:78,root:5,scale:"maggiore",swing:.3,prog:[1,4,0,5],sounds:["morbida","caldo","piano","flauto"],on:[0,0,0,0]},
 festa:{name:"Festa in maschera",mood:"Tutti a ballare",bpm:124,root:1,scale:"minore",swing:0,prog:[5,6,0,2],sounds:["elettronica","profondo","synth","synth"],on:[1,2,1,1]},
 duello:{name:"Duello sul tetto",mood:"Sfida finale",bpm:150,root:4,scale:"minore",swing:0,prog:[0,5,6,0],sounds:["taiko","acido","synth","koto"],on:[1,3,1,3]},
 bosco:{name:"Bosco incantato",mood:"Magia e meraviglia",bpm:92,root:7,scale:"maggiore",swing:0,prog:[0,4,5,3],sounds:["morbida","pizzicato","nuvola","campane"],on:[0,0,3,2]},
 tram:{name:"Tram di mezzanotte",mood:"Mistero e ricordi",bpm:84,root:2,scale:"dorica",swing:.2,prog:[0,3,6,4],sounds:["taiko","profondo","piano","koto"],on:[0,0,3,1]}};
const at=(scale,d)=>{const s=SCALES[scale][1],n=s.length;return s[(d%n+n)%n]+12*Math.floor(d/n)};
const fold=(m,low,high)=>{while(m<low)m+=12;while(m>high)m-=12;return m};
const hits=(row,text,v=1)=>[...text].flatMap((c,i)=>c==="."?[]:[{s:i,n:row,l:1,v:c==="x"?v:v*.5}]);
const bars=(rows,times=[0,1,2,3])=>times.flatMap(b=>rows.flatMap(([row,text,v])=>hits(row,text,v)).map(e=>({...e,s:e.s+b*BAR})));
// Ogni base ha quattro giri per parte. Nascono tutti dagli stessi accordi, quindi qualsiasi combinazione suona intonata.
function drumSlots(calm){
 const kick=calm?"x.....x...x.....":"x...x...x...x...";
 return [bars([[0,calm?"x.......x.......":"x.......x.x....."],[1,"....x.......x...",.7],[6,"o.x.o.x.o.x.o.x.",.8]]),
  bars([[0,kick],[1,"....x.......x..."],[2,"....x.......x...",.5],[3,"x.x.x.x.x.x.x.x.",.6],[4,"..............x.",.5]]),
  bars([[0,"x..x..x...x..x.."],[1,"....x..o.o..x..."],[3,"xoxoxoxoxoxoxoxo",.5],[7,"......x.......x.",.4]]),
  [...bars([[0,kick],[1,"....x.......x..."],[3,"x.x.x.x.x.x.x.x.",.6],[5,"...........x..x.",.7]],[0,1,2]),...bars([[0,"x...x...x...x..."],[1,"x.x.x.x.xxxxxxxx",.8],[5,"......x...x.x.x.",.9]],[3])]];
}
function tuned(style){
 const {scale,root,prog}=style,out={bass:[[],[],[],[]],chords:[[],[],[],[]],lead:[[],[],[],[]]};
 prog.forEach((d,b)=>{
  const o=b*BAR,low=fold(24+root+at(scale,d),33,44),tones=[0,2,4,6].map(k=>fold(48+root+at(scale,d+k),55,67)).sort((x,y)=>x-y),triad=[0,2,4].map(k=>fold(48+root+at(scale,d+k),55,67)).sort((x,y)=>x-y);
  const put=(part,i,s,n,l,v=.8)=>out[part][i].push({s:o+s,n,l,v});
  put("bass",0,0,low,14);
  for(const s of [0,4,8,12])put("bass",1,s,s===12?fold(24+root+at(scale,d+4),33,47):low,3,s?.7:.9);
  for(const s of [0,3,6,8,11,14])put("bass",2,s,[3,11].includes(s)?low+12:low,2,.8);
  for(let s=0;s<16;s+=2)put("bass",3,s,s%8===6?low+12:low,1,s%4?.65:.9);
  for(const n of tones)put("chords",0,0,n,15,.6);
  for(const s of [2,6,10,14])for(const n of triad)put("chords",1,s,n,1,.6);
  for(const s of [0,6,12])for(const n of tones)put("chords",2,s,n,s===12?4:6,s?.45:.6);
  [0,1,2,3,2,1,2,3].forEach((k,i)=>put("chords",3,i*2,tones[k]+(i===7?12:0),2,.6));
  const sing=k=>fold(60+root+at(scale,d+k),67,84);
  const lines=[[[0,4,6],[6,2,2],[8,0,6]],b%2?[[0,2,3],[4,1,2],[6,0,8]]:[[0,0,2],[2,2,2],[4,4,4],[10,2,2],[12,4,3]],[[0,0,2],[3,4,2],[6,2,2],[8,4,2],[11,0,2],[14,2,2]],[[0,0,1],[2,1,1],[4,2,2],[7,4,1],[8,4,2],[10,3,1],[12,2,2],[14,0,2]]];
  lines.forEach((line,i)=>line.forEach(([s,k,l])=>put("lead",i,s,sing(k),l,s?.65:.8)));
 });
 return out;
}
export function song(id="notte"){
 const x=Object.hasOwn(STYLES,id)?STYLES[id]:STYLES.notte,t=tuned(x),slots={drums:drumSlots(x.bpm<100),...t};
 return {v:1,title:x.name,style:id,bpm:x.bpm,root:x.root,scale:x.scale,swing:x.swing,parts:Object.fromEntries(Object.keys(PARTS).map((p,i)=>[p,{sound:x.sounds[i],vol:.8,on:x.on[i],slots:slots[p]}]))};
}
// Un seme dà sempre lo stesso brano.
export function random(seed){let a=seed>>>0;return ()=>{a=a+0x6D2B79F5>>>0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return ((t^t>>>14)>>>0)/4294967296}}
// "Sorprendimi": una base a caso, altra tonalità, e una melodia nuova che nei punti forti poggia sulle note dell'accordo.
export function surprise(seed){
 const r=random(seed),pickOne=a=>a[Math.floor(r()*a.length)],id=pickOne(Object.keys(STYLES)),x=STYLES[id];
 let s=song(id);
 s=setKey(s,Math.floor(r()*12),s.scale);s.bpm=Math.round(x.bpm*(.94+r()*.12));
 for(const p of Object.keys(PARTS)){s.parts[p].on=Math.floor(r()*4);if(r()<.4)s.parts[p].sound=pickOne(Object.keys(PARTS[p].sounds))}
 const pool=scaleNotes(s.root,s.scale,67,86),tune=[],rhythm=[];
 for(let i=0;i<BAR*2;)rhythm.push([i,i+=pickOne(i%4?[1,2,2]:[2,2,3,4,4,6])]);
 let k=Math.floor(pool.length/2);
 for(let half=0;half<2;half++)for(const [from,to] of rhythm){
  const step=half*32+from,d=x.prog[Math.floor(step/BAR)],tones=new Set([0,2,4].map(j=>(s.root+at(s.scale,d+j))%12));
  k=Math.max(0,Math.min(pool.length-1,k+pickOne([-2,-1,-1,0,1,1,2])));
  if(step%4===0){const near=pool.map((n,i)=>[Math.abs(i-k),i,n]).filter(e=>tones.has(e[2]%12)).sort((a,b)=>a[0]-b[0])[0];if(near)k=near[1]}
  if(from%8===0||r()>.18)tune.push({s:step,n:pool[k],l:Math.min(to,32)-from,v:step%8?.65:.8});
 }
 s.parts.lead.slots[0]=tune;s.parts.lead.on=0;s.title="Sorpresa "+(seed%1000);
 return s;
}
export const inScale=(m,root,scale)=>SCALES[scale][1].includes(((m-root)%12+12)%12);
export const scaleNotes=(root,scale,low,high)=>Array.from({length:high-low+1},(_,i)=>low+i).filter(m=>inScale(m,root,scale));
// Cambiando tonalità ogni nota tiene il suo grado; una nota fuori scala si sposta di pari passo.
export function setKey(s,root,scale){
 const from=SCALES[s.scale][1],to=SCALES[scale][1];let shift=((root-s.root)%12+12)%12;if(shift>6)shift-=12;
 const move=m=>{
  const rel=((m-s.root)%12+12)%12,g=from.indexOf(rel),base=m-rel+shift;
  if(g<0)return base+rel;
  if(from.length===to.length)return base+to[g];
  return base+to.reduce((a,b)=>Math.abs(b-rel)<Math.abs(a-rel)?b:a);
 };
 const parts={};
 for(const [p,x] of Object.entries(s.parts))parts[p]=p==="drums"?x:{...x,slots:x.slots.map(a=>a.map(e=>({...e,n:fold(move(e.n),24,107)})))};
 return {...s,root,scale,parts};
}
// Un brano letto da un archivio o da un file può essere rovinato: si tiene solo ciò che ha la forma giusta.
export function cleanSong(x){
 const num=(v,a,b,or)=>Number.isFinite(v)?Math.max(a,Math.min(b,v)):or;
 if(!x||typeof x!=="object"||!x.parts)return null;
 const base=song(x.style),scale=Object.hasOwn(SCALES,x.scale)?x.scale:base.scale;
 return {v:1,title:String(x.title??"Senza titolo").slice(0,60),style:Object.hasOwn(STYLES,x.style)?x.style:"notte",bpm:Math.round(num(x.bpm,50,190,base.bpm)),root:Math.round(num(x.root,0,11,base.root)),scale,swing:num(x.swing,0,.6,0),
  parts:Object.fromEntries(Object.keys(PARTS).map(p=>{const a=x.parts[p]??{},top=p==="drums"?DRUMS.length-1:107,low=p==="drums"?0:24;
   return [p,{sound:Object.hasOwn(PARTS[p].sounds,a.sound)?a.sound:base.parts[p].sound,vol:num(a.vol,0,1,.8),on:Math.round(num(a.on,-1,3,-1)),
    slots:[0,1,2,3].map(i=>(Array.isArray(a.slots?.[i])?a.slots[i]:[]).slice(0,900).filter(e=>e&&Number.isInteger(e.s)&&e.s>=0&&e.s<STEPS&&Number.isInteger(e.n)&&e.n>=low&&e.n<=top).map(e=>({s:e.s,n:e.n,l:Math.round(num(e.l,1,STEPS-e.s,1)),v:num(e.v,.1,1,.8)})))}]}))};
}
export const stepTime=bpm=>15/bpm;
// Lo swing ritarda gli ottavi in levare.
export const late=(step,swing,bpm)=>step%4===2?swing*stepTime(bpm)*1.4:0;
// Un ciclo che finirebbe oltre il brano arretra di battiti interi; se il brano è più corto del ciclo, si ripete tutto.
export function fitLoop(from,to,seconds,beat){
 if(!(to>from)||to<=seconds)return [from,to];
 const back=Math.ceil((to-seconds)/beat-1e-9)*beat;return from-back>=0?[from-back,to-back]:[0,seconds];
}
// Le sezioni di un brano finito: entra poco alla volta, respira a metà e si spegne.
export function arrange(s,seconds,auto=true){
 const on=Object.keys(PARTS).filter(p=>s.parts[p].on>=0),count=Math.max(1,Math.round(seconds/(STEPS*stepTime(s.bpm))));
 return Array.from({length:count},(_,i)=>{
  if(!auto||count<4)return on;
  const want=i===0?["chords","lead"]:i===count-1?["chords","lead"]:i===1?["chords","bass","drums"]:count>=7&&i===Math.floor(count*.55)?["chords","lead"]:["drums","bass","chords","lead"];
  const got=on.filter(p=>want.includes(p));return got.length?got:on;
 });
}
export function eventsOf(s,sections){
 const unit=stepTime(s.bpm);
 return sections.flatMap((parts,i)=>parts.flatMap(p=>s.parts[p].slots[s.parts[p].on].map(e=>({part:p,n:e.n,v:e.v,t:(i*STEPS+e.s)*unit+late(e.s,s.swing,s.bpm),d:e.l*unit})))).sort((a,b)=>a.t-b.t);
}
// --- Frequenze ------------------------------------------------------------------------------------------------------
export const BANDS=[
 {id:"sub",name:"Profondità",from:20,to:60,what:"Il rombo che si sente nella pancia",much:"Troppo rombo: copre tutto e molti altoparlanti distorcono.",little:"Manca il rombo profondo: va bene per un sottofondo, meno per ballare."},
 {id:"bassi",name:"Bassi",from:60,to:250,what:"Cassa e basso, la spinta del ritmo",much:"Bassi troppo forti: il brano rimbomba.",little:"Pochi bassi: il brano suona sottile."},
 {id:"caldi",name:"Medio-bassi",from:250,to:500,what:"Il corpo degli strumenti",much:"Suono ovattato, come da dietro una porta.",little:"Manca corpo: gli strumenti sembrano vuoti."},
 {id:"medi",name:"Medi",from:500,to:2000,what:"Voci e melodia",much:"Medi in eccesso: effetto telefono, stanca presto.",little:"Melodia e voci restano indietro."},
 {id:"presenza",name:"Medio-alti",from:2000,to:4000,what:"Le parole si capiscono qui",much:"Suono aggressivo: dopo un po’ dà fastidio.",little:"Poca chiarezza: i dettagli si perdono."},
 {id:"alti",name:"Alti",from:4000,to:8000,what:"Piatti, consonanti, pizzichi",much:"Troppo tagliente: piatti e “s” fischiano.",little:"Suono spento, senza brillantezza."},
 {id:"aria",name:"Aria",from:8000,to:16000,what:"Il soffio e il luccichio",much:"Fruscio in primo piano.",little:"Poco luccichio: suona un po’ chiuso."}];
// Livello di ogni fascia per ottava, in dB. Parte dalla pendenza media dei brani pubblicati (circa 5 dB per ottava in densità
// tra 100 Hz e 4 kHz, Pestana e altri 2013): è un'indicazione, non una regola.
export const TARGETS={
 canzone:{name:"Una canzone da ascoltare",dB:[-4,0,-3.5,-6.5,-9.5,-12.5,-17],free:[7,5,5,5,5,6,8]},
 sottofondo:{name:"Un sottofondo sotto le voci",dB:[-9,-1,-3.5,-9.5,-14,-15,-19],free:[9,5,5,4.5,4.5,6,9]}};
const dB=x=>10*Math.log10(Math.max(x,1e-14));
// power: energia per ogni riga dello spettro, distanti "width" Hz.
export function bandLevels(power,width){
 return BANDS.map(b=>{const a=Math.max(1,Math.round(b.from/width)),z=Math.max(a+1,Math.min(power.length,Math.round(b.to/width)));let sum=0;for(let i=a;i<z;i++)sum+=power[i];return dB(sum/Math.log2(b.to/b.from))});
}
export function judge(levels,target="canzone"){
 const t=TARGETS[target];if(Math.max(...levels)<-75)return null;
 const raw=levels.map((x,i)=>x-t.dB[i]),mid=[...raw].sort((a,b)=>a-b)[3];
 const bands=raw.map((x,i)=>{const delta=Math.round((x-mid)*10)/10;return {...BANDS[i],delta,state:delta>t.free[i]?"much":delta<-t.free[i]?"little":"ok"}});
 const wrong=bands.filter(b=>b.state!=="ok").sort((a,b)=>Math.abs(b.delta)-Math.abs(a.delta)),score=Math.max(0,Math.round(100-bands.reduce((n,b,i)=>n+Math.max(0,Math.abs(b.delta)-t.free[i])*4,0)));
 return {bands,wrong,score,head:!wrong.length?"Equilibrio buono":wrong.length===1?(wrong[0].state==="much"?"Quasi: c’è un eccesso":"Quasi: manca qualcosa"):"Da sistemare: "+wrong.length+" fasce su 7"};
}
// Quanto muovere l'equalizzatore: due terzi della differenza che esce dal margine, al massimo 9 dB.
export const correction=(v,target="canzone")=>v.bands.map((b,i)=>{const free=TARGETS[target].free[i]*.4,over=Math.abs(b.delta)-free;return b.state==="ok"?0:Math.round(-Math.sign(b.delta)*Math.min(9,over*.75)*10)/10});
export function fft(re,im){
 const n=re.length;
 for(let i=1,j=0;i<n;i++){let bit=n>>1;for(;j&bit;bit>>=1)j^=bit;j^=bit;if(i<j){[re[i],re[j]]=[re[j],re[i]];[im[i],im[j]]=[im[j],im[i]]}}
 for(let len=2;len<=n;len<<=1){
  const half=len>>1,cos=new Float64Array(half),sin=new Float64Array(half);
  for(let k=0;k<half;k++){cos[k]=Math.cos(-2*Math.PI*k/len);sin[k]=Math.sin(-2*Math.PI*k/len)}
  for(let i=0;i<n;i+=len)for(let k=0;k<half;k++){const a=i+k,b=a+half,x=re[b]*cos[k]-im[b]*sin[k],y=re[b]*sin[k]+im[b]*cos[k];re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}
 }
}
// Spettro medio di un brano intero, su al massimo 400 finestre.
export function spectrum(channels,size=8192){
 const n=channels[0].length,power=new Float64Array(size/2),frames=Math.max(1,Math.min(400,Math.floor(n/size)*2-1)),hop=frames>1?(n-size)/(frames-1):0;
 for(let f=0;f<frames;f++){
  const from=Math.max(0,Math.floor(f*hop)),re=new Float64Array(size),im=new Float64Array(size);
  for(let i=0;i<size;i++){const w=.5-.5*Math.cos(2*Math.PI*i/size);re[i]=(channels[0][from+i]||0)*w;im[i]=(channels[1]?.[from+i]||0)*w}
  // Un lato è la parte reale e l'altro l'immaginaria: una sola trasformata dà la media delle due energie, anche se i lati sono opposti.
  fft(re,im);for(let i=1;i<power.length;i++)power[i]+=(re[i]**2+im[i]**2+re[size-i]**2+im[size-i]**2)/2/channels.length*16/size**2/frames/3;
 }
 return power;
}
function biquad(x,b0,b1,b2,a0,a1,a2){
 b0/=a0;b1/=a0;b2/=a0;a1/=a0;a2/=a0;let x1=0,x2=0,y1=0,y2=0;const y=new Float32Array(x.length);
 for(let i=0;i<x.length;i++){const v=b0*x[i]+b1*x1+b2*x2-a1*y1-a2*y2;x2=x1;x1=x[i];y2=y1;y1=v;y[i]=v}return y;
}
// Volume percepito secondo ITU-R BS.1770: filtro K, blocchi di 400 ms, soglie a -70 LUFS e a -10 dB dalla media.
export function loudness(channels,rate){
 const k=channels.map(x=>{
  let w=Math.tan(Math.PI*1681.974450955533/rate),q=.7071752369554196,h=10**(3.999843853973347/20),b=h**.4996667741545416,a0=1+w/q+w*w;
  const y=biquad(x,h+b*w/q+w*w,2*(w*w-h),h-b*w/q+w*w,a0,2*(w*w-1),1-w/q+w*w);
  w=Math.tan(Math.PI*38.13547087602444/rate);q=.5003270373238773;a0=1+w/q+w*w;
  return biquad(y,1*a0,-2*a0,1*a0,a0,2*(w*w-1),1-w/q+w*w);
 }),size=Math.round(rate*.4),hop=Math.round(rate*.1),blocks=[];
 for(let i=0;i+size<=k[0].length;i+=hop){let e=0;for(const c of k){let s=0;for(let j=i;j<i+size;j++)s+=c[j]*c[j];e+=s/size}blocks.push(e*(channels.length===1?2:1))}
 const mean=a=>a.reduce((n,x)=>n+x,0)/a.length,lufs=e=>-.691+10*Math.log10(e),first=blocks.filter(e=>lufs(e)>-70);
 if(!first.length)return null;
 const gate=lufs(mean(first))-10;return Math.round(lufs(mean(first.filter(e=>lufs(e)>gate)))*10)/10;
}
export function peakOf(channels){let p=0;for(const c of channels)for(let i=0;i<c.length;i++){const a=Math.abs(c[i]);if(a>p)p=a}return p}
// Quanto i due lati si somigliano: sotto zero, su un telefono con un solo altoparlante una parte sparisce.
export function likeness([l,r]){if(!r)return 1;let a=0,b=0,c=0;for(let i=0;i<l.length;i+=3){a+=l[i]*r[i];b+=l[i]*l[i];c+=r[i]*r[i]}return b&&c?a/Math.sqrt(b*c):1}
// Velocità e primo battito: quanto si ripetono gli attacchi. È una stima, i brani suonati a mano possono ingannarla.
export function findBeat(channels,rate){
 const hop=Math.round(rate/100),x=channels[0],y=channels[1]??x,fps=rate/hop,start=Math.floor(Math.max(0,x.length/hop-9000)*.3),n=Math.min(9000,Math.floor(x.length/hop)-start);
 if(n<fps*4)return null;
 // Due fasce: i colpi bassi contano quanto quelli acuti.
 const on=new Float64Array(n);let low=0,p1=0,p2=0;const c=1-Math.exp(-2*Math.PI*150/rate);
 for(let f=0;f<n;f++){let a=0,b=0;for(let i=0;i<hop;i+=2){const v=(x[(start+f)*hop+i]+y[(start+f)*hop+i])/2;low+=(v-low)*c*2;a+=low*low;b+=(v-low)**2}
  a=Math.log1p(a/hop*2000);b=Math.log1p(b/hop*2000);if(f)on[f]=Math.max(0,a-p1)*1.5+Math.max(0,b-p2);p1=a;p2=b}
 const avg=on.reduce((s,v)=>s+v,0)/n;if(!(avg>1e-5))return null;
 const wave=(bpm,k=1)=>{const w=2*Math.PI*bpm*k/60/fps;let a=0,b=0;for(let i=0;i<n;i++){const v=on[i]-avg;a+=v*Math.cos(w*i);b+=v*Math.sin(w*i)}return [Math.hypot(a,b)/n,Math.atan2(b,a)]};
 // Le armoniche separano la velocità giusta dalle sue metà e dai suoi doppi.
 const rank=bpm=>{const lag=60*fps/bpm;let near=0,all=0;for(let i=0;i+2*lag+1<n;i++){const v=on[i]-avg;const l=(d)=>{const k=i+d,j=Math.floor(k);return on[j]+(on[j+1]-on[j])*(k-j)-avg};near+=v*l(lag)+v*l(2*lag);all+=v*v}return (wave(bpm)[0]+wave(bpm,2)[0]*.6+wave(bpm,4)[0]*.4)*Math.max(.05,near/(all||1))*Math.exp(-(Math.log2(bpm/115)**2)*1.1)};
 let best=0,top=-1;for(let bpm=65;bpm<=185;bpm+=.5){const s=rank(bpm);if(s>top){top=s;best=bpm}}
 let fine=best;top=-1;for(let bpm=best-.8;bpm<=best+.8;bpm+=.02){const s=wave(bpm)[0]+wave(bpm,2)[0]+wave(bpm,4)[0];if(s>top){top=s;fine=bpm}}
 if(Math.abs(fine-Math.round(fine))<.07)fine=Math.round(fine);
 const beat=60/fine,phase=beatPhase(on,avg,fine,fps);
 return {bpm:Math.round(fine*100)/100,first:((start*hop/rate+phase)%beat+beat)%beat};
}
function beatPhase(on,avg,bpm,fps){const lag=60*fps/bpm;let best=0,top=-1;for(let p=0;p<lag;p+=.5){let s=0;for(let t=p;t<on.length-1;t+=lag){const j=Math.floor(t);s+=on[j]+(on[j+1]-on[j])*(t-j)}if(s>top){top=s;best=p}}return best/fps}
export function wav(channels,rate){
 const n=channels[0].length,c=channels.length,out=new DataView(new ArrayBuffer(44+n*c*2)),text=(o,s)=>[...s].forEach((x,i)=>out.setUint8(o+i,x.charCodeAt(0)));
 text(0,"RIFF");out.setUint32(4,36+n*c*2,true);text(8,"WAVEfmt ");out.setUint32(16,16,true);out.setUint16(20,1,true);out.setUint16(22,c,true);out.setUint32(24,rate,true);out.setUint32(28,rate*c*2,true);out.setUint16(32,c*2,true);out.setUint16(34,16,true);text(36,"data");out.setUint32(40,n*c*2,true);
 for(let i=0,o=44;i<n;i++)for(let k=0;k<c;k++,o+=2){const v=Math.max(-1,Math.min(1,channels[k][i]));out.setInt16(o,Math.round(v*32767),true)}
 return out.buffer;
}
export const clock=s=>Math.floor(s/60)+":"+String(Math.floor(s%60)).padStart(2,"0");
