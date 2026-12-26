import {fitLoop,hz,stepTime,STEPS,BAR,PARTS,arrange,eventsOf,late,loudness,peakOf,song as ready,random} from "./theory.mjs";
// Tutti i suoni sono calcolati qui: nessun campione di altri, quindi nessun diritto da pagare.
const TAU=2*Math.PI;
function drum(kit,row,rate){
 const r=random(row*31+7),noise=()=>r()*2-1,make=(s,f)=>{const x=new Float32Array(Math.round(s*rate));for(let i=0;i<x.length;i++)x[i]=f(i/rate);const e=Math.min(x.length,200);for(let i=0;i<e;i++)x[x.length-1-i]*=i/e;return x};
 const soft=kit==="morbida",taiko=kit==="taiko";let ph=0,lp=0,hp=0;
 const low=(x,c)=>lp+=(x-lp)*(1-Math.exp(-TAU*c/rate)),high=(x,c)=>{hp+=(x-hp)*(1-Math.exp(-TAU*c/rate));return x-hp};
 const thud=(s,from,to,drop,decay,click=0)=>make(s,t=>{ph+=TAU*(to+(from-to)*Math.exp(-t*drop))/rate;return Math.tanh((Math.sin(ph)*Math.exp(-t*decay)+noise()*click*Math.exp(-t*220))*1.3)*.6});
 const metal=(s,decay,level)=>make(s,t=>{let x=0;for(const f of [3170,4210,5430,6790,8110,9870])x+=Math.sign(Math.sin(TAU*f*t));return high(x/6*.5+noise()*.6,7000)*Math.exp(-t*decay)*level*Math.min(1,t*4000)});
 return [
  ()=>taiko?thud(1.1,115,58,28,5,.35):soft?thud(.4,120,56,38,11,.16):thud(.4,180,54,45,10,.4),
  ()=>taiko?thud(.6,240,150,40,12,.5):make(soft?.24:.3,t=>{ph+=TAU*(soft?175:195)/rate;return Math.tanh(Math.sin(ph)*Math.exp(-t*28)*.6+high(noise(),soft?900:1600)*Math.exp(-t*(soft?24:16))*.6)*.75}),
  ()=>make(.32,t=>{const b=t<.033?Math.exp(-(t%.011)*330):Math.exp(-(t-.033)*(taiko?30:20));return low(high(noise(),1000),taiko?2800:5200)*b*.75}),
  ()=>metal(.09,soft?60:55,soft?.6:.5),()=>metal(.5,soft?11:8,soft?.5:.4),
  ()=>taiko?thud(.8,180,92,25,7,.3):thud(.45,210,105,20,9,.12),
  ()=>make(.1,t=>high(noise(),5200)*Math.min(1,t*90)*Math.exp(-t*34)*(soft?1:.6)),
  ()=>make(taiko?.7:.5,t=>(Math.sin(TAU*2093*t)+.6*Math.sin(TAU*3135*t)+.3*Math.sin(TAU*5588*t))*Math.exp(-t*(taiko?7:11))*.24)][row]();
}
export function pluck(sound,midi,rate){
 const f=hz(midi),r=random(midi*97+3);
 if(sound==="koto"||sound==="pizzicato"){
  const s=sound==="koto"?2.2:1.1,x=new Float32Array(Math.round(s*rate)),size=rate/f,n=Math.floor(size-1.5),frac=size-1.5-n,line=new Float32Array(n+2);let prev=0;
  for(let i=0;i<line.length;i++){prev=prev*.35+(r()*2-1)*.65;line[i]=prev}
  const keep=Math.pow(.001,1/(f*(sound==="koto"?2.6:.9)));let last=0;
  // Corda pizzicata (Karplus-Strong): un soffio che gira in un anello lungo quanto la nota.
  for(let i=0,p=0;i<x.length;i++){const q=(p+1)%line.length,y=line[p]*frac+line[q]*(1-frac);line[p]=(y+last)*.5*keep;x[i]=last=y;p=q}
  return shape(x,rate,.5);
 }
 const s=sound==="campane"?2.4:2.6,x=new Float32Array(Math.round(s*rate));
 if(sound==="campane")for(let i=0;i<x.length;i++){const t=i/rate;x[i]=(Math.sin(TAU*f*t+1.6*Math.exp(-t*7)*Math.sin(TAU*f*3.5*t))*Math.exp(-t*3)+.35*Math.sin(TAU*f*2.01*t)*Math.exp(-t*4.5))}
 else for(let k=1;k<=8&&f*k<rate/2.2;k++){const w=TAU*f*k*Math.sqrt(1+.0004*k*k)/rate,d=Math.exp(-(.9+.4*k+f/900)/rate),a=k**-1.25;let e=a;for(let i=0;i<x.length;i++){x[i]+=Math.sin(w*i)*e;e*=d}}
 return shape(x,rate,.5);
}
function shape(x,rate,level){let p=0;for(const v of x)p=Math.max(p,Math.abs(v));const a=Math.round(rate*.002),z=Math.min(x.length,Math.round(rate*.25));for(let i=0;i<x.length;i++)x[i]*=level/(p||1);for(let i=0;i<a;i++)x[i]*=i/a;for(let i=0;i<z;i++)x[x.length-1-i]*=i/z;return x}
const EXTRA={
 tram:["Campana del tram",2.2,(t)=>[0,.42].reduce((s,at)=>t<at?s:s+[[1180,2.6,1],[2360,4,.5],[3190,5,.35],[4720,8,.2]].reduce((n,[f,d,a])=>n+Math.sin(TAU*f*(t-at))*Math.exp(-(t-at)*d)*a,0),0)*.22],
 salita:["Salita",3.2,(t,n)=>(n*.35*(t/3.2)**2+.25*(t/3.2)*Math.sin(TAU*(180*t+140*t*t)))*.9],
 boom:["Boom",2.6,(t,n)=>Math.tanh((Math.sin(TAU*(34*t-6.5*Math.exp(-t*9)))*Math.exp(-t*1.7)*1.6+n*.5*Math.exp(-t*14)))*.9],
 magia:["Magia",2.4,t=>[84,88,91,95,98,103].reduce((s,m,i)=>{const u=t-i*.08;return u<0?s:s+Math.sin(TAU*hz(m)*u)*Math.exp(-u*3.4)},0)*.16],
 laser:["Laser",.5,t=>Math.sign(Math.sin(TAU*(300*t-120*Math.exp(-t*14))))*Math.exp(-t*8)*.28],
 battito:["Battito",1.2,t=>[.02,.3].reduce((s,at)=>t<at?s:s+Math.sin(TAU*54*(t-at))*Math.exp(-(t-at)*15),0)*.9]};
export const SHOTS=Object.fromEntries(Object.entries(EXTRA).map(([k,v])=>[k,v[0]]));
// I suoni a decadimento sono preparati una volta e tenuti: così anche un telefono regge molte note insieme.
export function kit(ctx){
 const kept=new Map(),rate=ctx.sampleRate;
 const buffer=(key,make)=>{let b=kept.get(key);if(!b){const x=make();b=ctx.createBuffer(1,x.length,rate);b.copyToChannel(x,0);kept.set(key,b)}return b};
 return {drum:(k,row)=>buffer("d"+k+row,()=>drum(k,row,rate)),pluck:(s,m)=>buffer(s+m,()=>pluck(s,m,rate)),
  shot:k=>buffer("s"+k,()=>{const [,sec,f]=EXTRA[k],r=random(5),x=new Float32Array(Math.round(sec*rate));let lp=0;for(let i=0;i<x.length;i++){lp+=(r()*2-1-lp)*.3;x[i]=f(i/rate,lp*1.6)*Math.min(1,(x.length-i)/2400)}return x})};
}
const LEVEL={piano:.62,campane:.4,koto:.55,pizzicato:.8,nuvola:.075,synth:.085,flauto:.14,gioco:.1,caldo:.36,profondo:.36,acido:.22};
export function playNote(ctx,sounds,out,part,sound,n,t,length,v=.8){
 const g=ctx.createGain();g.connect(out);
 const sample=(b,level)=>{const s=ctx.createBufferSource();s.buffer=b;s.connect(g);g.gain.setValueAtTime(level,t);s.start(t);return s};
 if(part==="drums")return sample(sounds.drum(sound,n),v*.9);
 if(["piano","campane","koto","pizzicato"].includes(sound)){
  const s=sample(sounds.pluck(sound,n),v*LEVEL[sound]*(part==="chords"?.55:1)),end=t+length+(sound==="piano"?.35:.9);
  g.gain.setValueAtTime(v*LEVEL[sound]*(part==="chords"?.55:1),Math.max(t,end-.3));g.gain.linearRampToValueAtTime(0,end);s.stop(end+.02);return s;
 }
 const f=hz(n),low=ctx.createBiquadFilter();low.connect(g);
 const [a,rel,cut,q,waves]={nuvola:[.35,.7,1500,.3,[["sawtooth",-9],["sawtooth",8],["triangle",0]]],synth:[.012,.18,part==="chords"?2300:3600,1,[["sawtooth",-8],["sawtooth",7]]],flauto:[.06,.14,f*5,.2,[["sine",0],["triangle",3]]],gioco:[.004,.05,7000,.2,[["square",0]]],
  caldo:[.01,.1,520,.4,[["triangle",0],["sine",0]]],profondo:[.006,.22,900,.3,[["sine",0]]],acido:[.004,.06,300,9,[["sawtooth",0]]]}[sound];
 const top=v*LEVEL[sound],end=t+Math.max(length,a+.02),stop=end+rel;
 low.frequency.setValueAtTime(cut,t);low.Q.value=q;
 if(sound==="acido"){low.frequency.setValueAtTime(260+v*1700,t);low.frequency.exponentialRampToValueAtTime(260,t+.24)}
 if(sound==="synth"){low.frequency.setValueAtTime(cut*1.5,t);low.frequency.exponentialRampToValueAtTime(cut*.6,t+.4)}
 g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(top,t+a);g.gain.setTargetAtTime(top*(sound==="nuvola"||sound==="flauto"?1:.65),t+a,.25);g.gain.setTargetAtTime(0,end,rel/4);
 let last;
 for(const [type,cents] of waves){
  const o=ctx.createOscillator();o.type=type;o.detune.value=cents;o.frequency.setValueAtTime(f,t);
  if(sound==="profondo"){o.frequency.setValueAtTime(f*2.6,t);o.frequency.exponentialRampToValueAtTime(f,t+.06)}
  if(sound==="flauto"){const w=ctx.createOscillator(),d=ctx.createGain();w.frequency.value=5.1;d.gain.setValueAtTime(0,t);d.gain.linearRampToValueAtTime(9,t+.5);w.connect(d).connect(o.detune);w.start(t);w.stop(stop)}
  o.connect(low);o.start(t);o.stop(stop);last=o;
 }
 return last;
}
export function room(ctx,seconds=2.2){
 const n=Math.round(seconds*ctx.sampleRate),b=ctx.createBuffer(2,n,ctx.sampleRate);
 for(let c=0;c<2;c++){const r=random(c+11),x=b.getChannelData(c);let lp=0;for(let i=0;i<n;i++){const t=i/ctx.sampleRate;lp+=(r()*2-1-lp)*(.55*Math.exp(-t*1.4)+.05);x[i]=lp*Math.exp(-t*3.1)*(t<.012?t/.012:1)}}
 return b;
}
const WET={drums:.06,bass:0,chords:.28,lead:.34};
function desk(ctx,out){
 const wet=ctx.createConvolver(),back=ctx.createGain();wet.buffer=room(ctx);back.gain.value=.5;wet.connect(back).connect(out);
 return Object.fromEntries(Object.keys(PARTS).map(p=>{const g=ctx.createGain(),send=ctx.createGain();send.gain.value=WET[p];g.connect(out);g.connect(send).connect(wet);return [p,g]}));
}
const level=x=>x.vol**1.6*1.25;
// Un brano finito, calcolato più in fretta di quanto duri, portato al volume dei video (-14 LUFS) senza superare -1 dB.
// Ogni parte si calcola una volta sola, per un giro e la sua coda, poi si somma dove serve: un minuto e mezzo costa come dieci secondi.
export async function renderSong(s,seconds,{auto=true,tail=true,rate=48000}={}){
 const sections=arrange(s,seconds,auto),turn=STEPS*stepTime(s.bpm),n=Math.ceil((sections.length*turn+(tail?2.5:0))*rate),out=new AudioBuffer({numberOfChannels:2,length:n,sampleRate:rate}),sum=[out.getChannelData(0),out.getChannelData(1)];
 await Promise.all([...new Set(sections.flat())].map(async p=>{
  const ctx=new OfflineAudioContext(2,Math.ceil((turn+2.5)*rate),rate),g=desk(ctx,ctx.destination)[p],sounds=kit(ctx);g.gain.value=level(s.parts[p]);
  for(const e of eventsOf(s,[[p]]))playNote(ctx,sounds,g,p,s.parts[p].sound,e.n,e.t,e.d,e.v);
  const b=await ctx.startRendering();
  sections.forEach((parts,i)=>{if(!parts.includes(p))return;const at=Math.round(i*turn*rate);for(let c=0;c<2;c++){const x=b.getChannelData(c),to=sum[c],m=Math.min(x.length,n-at);for(let k=0;k<m;k++)to[at+k]+=x[k]}});
 }));
 finish(out);return out;
}
export function finish(b){
 const x=[...Array(b.numberOfChannels)].map((_,i)=>b.getChannelData(i)),now=loudness(x,b.sampleRate);if(now==null)return b;
 // I colpi più alti si arrotondano appena, così il volume arriva dove serve.
 const gain=Math.min(10**((-14-now)/20),1.6/(peakOf(x)||1)),knee=.7,top=.89;
 for(const c of x)for(let i=0;i<c.length;i++){const v=c[i]*gain,a=Math.abs(v);c[i]=a<=knee?v:Math.sign(v)*(knee+(top-knee)*Math.tanh((a-knee)/(top-knee)))}
 return b;
}
export const EQ=[[40,"lowshelf"],[120,"peaking"],[350,"peaking"],[1000,"peaking"],[2800,"peaking"],[5600,"peaking"],[11000,"highshelf"]];
export async function engine(){
 const ctx=new (window.AudioContext||window.webkitAudioContext)({latencyHint:"interactive"});
 await ctx.audioWorklet.addModule("/musica/deck.js");
 const G=(v=1)=>{const g=ctx.createGain();g.gain.value=v;return g},glide=(p,v,s=.02)=>p.setTargetAtTime(v,ctx.currentTime,s);
 const mix=G(),dry=G(),post=G(),eq=EQ.map(([f,type])=>{const b=ctx.createBiquadFilter();b.type=type;b.frequency.value=f;b.Q.value=.9;return b});
 // Effetti
 const echo=ctx.createDelay(2),again=G(.45),echoIn=G(0),hall=ctx.createConvolver(),hallIn=G(0),flange=ctx.createDelay(.03),flangeIn=G(0),lfo=ctx.createOscillator(),depth=G(.0022),gate=G();
 hall.buffer=room(ctx,3.2);flange.delayTime.value=.004;lfo.frequency.value=.22;lfo.connect(depth).connect(flange.delayTime);lfo.start();
 mix.connect(gate);gate.connect(dry).connect(post);
 gate.connect(echoIn).connect(echo).connect(post);echo.connect(again).connect(echo);
 gate.connect(hallIn).connect(hall).connect(post);gate.connect(flangeIn).connect(flange).connect(post);
 let end=post;for(const b of eq){end.connect(b);end=b}
 const seen=ctx.createAnalyser(),wave=ctx.createAnalyser(),limit=ctx.createDynamicsCompressor(),clip=ctx.createWaveShaper(),volume=G(.8),straight=G(1),phoneIn=G(0),out=G();
 seen.fftSize=8192;seen.smoothingTimeConstant=.72;wave.fftSize=2048;
 limit.threshold.value=-6;limit.knee.value=6;limit.ratio.value=16;limit.attack.value=.003;limit.release.value=.16;
 // La curva tiene un po' di spazio sopra lo zero, poi piega: niente scrosci anche alzando tutto.
 clip.curve=Float32Array.from({length:2049},(_,i)=>{const x=i/1024-1;return Math.tanh(x*2)/Math.tanh(2)*.95});
 const lower=G(.5);end.connect(seen);end.connect(limit);limit.connect(lower).connect(clip).connect(out);out.connect(wave);
 // Come suona dall'altoparlante di un telefono: un solo lato, senza bassi.
 const mono=G();mono.channelCount=1;mono.channelCountMode="explicit";const cut1=ctx.createBiquadFilter(),cut2=ctx.createBiquadFilter(),cut3=ctx.createBiquadFilter();cut1.type=cut2.type="highpass";cut1.frequency.value=cut2.frequency.value=320;cut3.type="lowpass";cut3.frequency.value=9000;
 out.connect(straight).connect(volume);out.connect(phoneIn).connect(mono).connect(cut1).connect(cut2).connect(cut3).connect(volume);volume.connect(ctx.destination);
 // Il brano a passi
 const seq=G(),parts=desk(ctx,seq),sounds=kit(ctx);seq.connect(mix);
 let song=ready("notte"),playing=false,step=0,next=0,timer=0,heard=[],want={},origin=null;
 const listeners=new Set(),say=(k,x)=>listeners.forEach(f=>f(k,x));
 const setLevels=()=>{for(const p of Object.keys(PARTS))glide(parts[p].gain,level(song.parts[p]))};
 function tick(){
  const ahead=document.hidden?2.6:.16,now=ctx.currentTime;
  if(next<now-.3)next=now+.05; // Il dispositivo si era addormentato.
  while(playing&&next<now+ahead){
   const turn=step%BAR===0&&Object.keys(want).length;
   if(turn){for(const [p,i] of Object.entries(want))song.parts[p].on=i;want={}}
   for(const [p,x] of Object.entries(song.parts))if(x.on>=0)for(const e of x.slots[x.on])if(e.s===step)playNote(ctx,sounds,parts[p],p,x.sound,e.n,next+late(step,song.swing,song.bpm),e.l*stepTime(song.bpm),e.v);
   heard.push({step,time:next});if(heard.length>400)heard.shift();
   if(turn)say("slots");
   next+=stepTime(song.bpm);step=(step+1)%STEPS;
  }
 }
 const seqBeat=at=>{const h=heard.findLast(h=>h.time<=at)??heard[0];return h?h.step/4+(at-h.time)/(60/song.bpm):0};
 // Un mixer con due piatti
 const cross=[G(1),G(1)];
 function deck(i){
  const node=new AudioWorkletNode(ctx,"aion-deck",{numberOfInputs:0,outputChannelCount:[2]}),bands=[["lowshelf",220],["peaking",1000],["highshelf",3800]].map(([type,f])=>{const b=ctx.createBiquadFilter();b.type=type;b.frequency.value=f;if(type==="peaking")b.Q.value=.6;return b});
  const lp=ctx.createBiquadFilter(),hp=ctx.createBiquadFilter(),fader=G(.9),meter=ctx.createAnalyser();lp.type="lowpass";hp.type="highpass";lp.frequency.value=20000;hp.frequency.value=10;lp.Q.value=hp.Q.value=1.2;meter.fftSize=512;
  node.connect(bands[0]).connect(bands[1]).connect(bands[2]).connect(lp).connect(hp).connect(fader).connect(cross[i]).connect(mix);fader.connect(meter);
  const x={name:"",bpm:null,first:0,seconds:0,peaks:null,rate:1,playing:false,pos:0,at:0,loop:null,cues:[null,null,null,null],cue:0,meter};
  node.port.onmessage=({data})=>{const was=x.playing;x.pos=data.pos;x.at=data.at;x.speed=data.speed;x.playing=data.playing;if(was!==x.playing)say("deck",i)};
  const send=m=>node.port.postMessage(m);
  return Object.assign(x,{
   load(b,{name,bpm,first=0}){
    const ch=c=>{const a=b.getChannelData(Math.min(c,b.numberOfChannels-1)),o=new Int16Array(a.length);for(let k=0;k<a.length;k++)o[k]=Math.max(-1,Math.min(1,a[k]))*32767;return o},l=ch(0),r=ch(1);
    const n=600,size=l.length/n,peaks=new Float32Array(n);for(let k=0;k<n;k++){let p=0;for(let j=Math.floor(k*size),z=Math.floor((k+1)*size);j<z;j+=7)p=Math.max(p,Math.abs(l[j]));peaks[k]=p/32768}
    Object.assign(x,{name,bpm,first,seconds:b.duration,peaks,rate:1,pos:0,at:0,loop:null,cue:0,cues:[null,null,null,null],playing:false});
    send({do:"load",l,r});send({do:"rate",rate:1});
    // I trasferimenti copiano: su un telefono è più sicuro che perdere il brano a metà.
   },
   play(){x.playing=true;if(x.pos>=x.seconds-.05)x.seek(0);send({do:"play"})},stop(){x.playing=false;send({do:"stop"})},
   seek(pos,more={}){pos=Math.max(0,Math.min(x.seconds,pos));x.pos=pos;x.at=ctx.currentTime;send({do:"jump",pos,...more})},
   setRate(r){x.rate=r;send({do:"rate",rate:r})},setLoop(from,to){[from,to]=fitLoop(from,to,x.seconds,60/(x.bpm||120));x.loop=to>from?[from,to]:null;send({do:"loop",from,to})},hold(pos){send({do:"hold",pos})},
   now(t=ctx.currentTime){return x.playing?x.pos+(t-x.at)*x.rate:x.pos},
   beat(t){return x.bpm?(x.now(t)-x.first)*x.bpm/60:0},
   eq(k,v){glide(bands[k].gain,v<=-.98?-40:v*(v<0?24:9))},
   filter(v){glide(lp.frequency,v<-.03?18000*(200/18000)**(-v):20000);glide(hp.frequency,v>.03?30*(7000/30)**v:10)},
   volume(v){glide(fader.gain,v**1.5)}
  });
 }
 const decks=[deck(0),deck(1)];
 const effects={eco:0,sala:0,onda:0,taglio:0};let chop=null,chopDepth=null;
 const cutter=()=>{chop?.stop();chop=chopDepth=null;glide(gate.gain,1);if(effects.taglio){const beat=60/tempo();const t=playing?next-(step%2)*stepTime(song.bpm):ctx.currentTime+.05;chop=ctx.createOscillator();chop.type="square";chop.frequency.value=2/beat;chopDepth=G(effects.taglio*.5);gate.gain.cancelScheduledValues(0);gate.gain.setValueAtTime(1-effects.taglio*.5,ctx.currentTime);chop.connect(chopDepth).connect(gate.gain);chop.start(t)}};
 const tempo=()=>{const d=decks.find(x=>x.playing&&x.bpm);return playing||!d?song.bpm:d.bpm*d.rate};
 const recTo=ctx.createMediaStreamDestination();out.connect(recTo);let recorder=null;
 const live=()=>playing||decks.some(d=>d.playing);
 const api={ctx,decks,seen,wave,effects,sounds,
  get song(){return song},get playing(){return playing},get want(){return want},get live(){return live()},tempo,
  on:f=>{listeners.add(f);return ()=>listeners.delete(f)},wake:()=>ctx.state==="running"?null:ctx.resume(),
  setSong(s){song=s;want={};setLevels();say("song")},levels:setLevels,
  choose(p,i){if(!playing){song.parts[p].on=i;say("slots");return}want[p]=(p in want?want[p]:song.parts[p].on)===i&&i>=0?-1:i;if(want[p]===song.parts[p].on)delete want[p];say("slots")},
  play(){if(playing)return;ctx.resume();playing=true;step=0;heard=[];next=ctx.currentTime+.08;glide(seq.gain,1,.005);timer=setInterval(tick,40);tick();say("play")},
  stop(){if(!playing)return;playing=false;clearInterval(timer);for(const [p,i] of Object.entries(want))song.parts[p].on=i;want={};glide(seq.gain,0,.03);say("play");say("slots")},
  tick,stepNow(){if(!playing)return -1;const t=ctx.currentTime;return heard.findLast(h=>h.time<=t)?.step??-1},
  beatNow(){const t=ctx.currentTime,d=decks.find(x=>x.playing&&x.bpm);return playing?seqBeat(t):d?d.beat(t):null},
  note(p,n,length=.3){ctx.resume();if(!playing)glide(seq.gain,1,.002);playNote(ctx,sounds,parts[p],p,song.parts[p].sound,n,ctx.currentTime+.005,length,.85)},
  shot(k){ctx.resume();const s=ctx.createBufferSource(),g=G(.8);s.buffer=sounds.shot(k);s.connect(g).connect(mix);s.start()},
  tone:null,
  startTone(f){ctx.resume();if(!api.tone){const o=ctx.createOscillator(),g=G(0);o.connect(g).connect(volume);o.start();glide(g.gain,.16,.02);api.tone={o,g}}glide(api.tone.o.frequency,f,.01)},
  stopTone(){const x=api.tone;if(!x)return;api.tone=null;glide(x.g.gain,0,.02);x.o.stop(ctx.currentTime+.2)},
  effect(k,v){effects[k]=v;echo.delayTime.value=Math.min(1.9,.75*60/tempo());if(k==="eco")glide(echoIn.gain,v*.7);if(k==="sala")glide(hallIn.gain,v*1.1);if(k==="onda")glide(flangeIn.gain,v*.9);if(k==="taglio")cutter()},
  retime(){echo.delayTime.value=Math.min(1.9,.75*60/tempo());if(effects.taglio)cutter()},
  crossfade(v){glide(cross[0].gain,Math.cos(v*Math.PI/2));glide(cross[1].gain,Math.sin(v*Math.PI/2))},
  equal(g){g.forEach((v,i)=>glide(eq[i].gain,v))},phone(on){glide(straight.gain,on?0:1);glide(phoneIn.gain,on?2:0)},volume(v){glide(volume.gain,v**1.6)},
  // Stessa velocità e stesso battito dell'altro piatto, o del brano a passi se l'altro è fermo.
  sync(i){
   const x=decks[i],o=decks[1-i],lead=o.playing&&o.bpm?{bpm:o.bpm*o.rate,beat:t=>o.beat(t)}:playing?{bpm:song.bpm,beat:seqBeat}:null;
   if(!x.bpm||!lead)return false;
   let rate=lead.bpm/x.bpm;while(rate>1.42)rate/=2;while(rate<.71)rate*=2;
   const at=ctx.currentTime+.12,k=x.bpm*rate/lead.bpm,mine=x.playing?x.beat(ctx.currentTime)+.12*x.bpm*x.rate/60:(x.pos-x.first)*x.bpm/60,theirs=lead.beat(at)*k;
   let off=((theirs-mine)%1+1)%1;if(off>.5)off-=1;let beat=mine+off;while(x.first+beat*60/x.bpm<0)beat++;
   x.rate=rate;const pos=x.first+beat*60/x.bpm;x.pos=pos;x.at=at;x.playing=true;node_jump(i,{at,pos,rate,play:true});return true;
  },
  record(){
   ctx.resume();const type=["audio/webm;codecs=opus","audio/mp4","audio/ogg;codecs=opus"].find(t=>window.MediaRecorder?.isTypeSupported(t));if(!type)return false;
   const bits=[];recorder=new MediaRecorder(recTo.stream,{mimeType:type,audioBitsPerSecond:192000});recorder.ondataavailable=e=>bits.push(e.data);
   recorder.done=new Promise(r=>recorder.onstop=()=>r(new Blob(bits,{type})));recorder.start(1000);return true;
  },
  async cutRecord(){const r=recorder;recorder=null;if(!r)return null;r.stop();return r.done},
  silence(){api.stop();decks.forEach(d=>d.stop());api.stopTone();for(const k of Object.keys(effects))api.effect(k,0)}
 };
 const node_jump=(i,m)=>decks[i].seek(m.pos,m);
 api.crossfade(0);setLevels();return api;
}
