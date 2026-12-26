import test from "node:test";
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
import {late,fitLoop,STYLES,PARTS,STEPS,BANDS,TARGETS,song,surprise,setKey,cleanSong,inScale,arrange,eventsOf,stepTime,noteName,hz,midiOf,bandLevels,judge,correction,spectrum,loudness,findBeat,wav,peakOf,likeness} from "../public/musica/theory.mjs";
const rate=48000,tone=(f,seconds,level=1)=>Float32Array.from({length:seconds*rate},(_,i)=>level*Math.sin(2*Math.PI*f*i/rate));
test("every ready-made pattern stays in its scale and inside the grid",()=>{
 for(const s of [...Object.keys(STYLES).map(song),...Array.from({length:60},(_,i)=>surprise(i*7919))]){
  assert.deepEqual(cleanSong(JSON.parse(JSON.stringify(s))),s);
  for(const p of ["bass","chords","lead"])for(const slot of s.parts[p].slots){assert.ok(slot.length);for(const e of slot){assert.ok(inScale(e.n,s.root,s.scale),s.title+" "+p+" "+noteName(e.n));assert.ok(e.s+e.l<=STEPS)}}
 }
 assert.deepEqual(surprise(5),surprise(5));
});
test("changing key keeps the tune, and going back restores it",()=>{
 const s=song("notte"),up=setKey(s,0,"minore");
 assert.ok(up.parts.lead.slots[0].every((e,i)=>e.n-s.parts.lead.slots[0][i].n===3));
 assert.deepEqual(setKey(up,9,"minore"),s);
 for(const scale of ["maggiore","pentaminore","blues"])assert.ok(setKey(s,2,scale).parts.lead.slots[0].every(e=>inScale(e.n,2,scale)));
});
test("a damaged song is refused or repaired",()=>{
 assert.equal(cleanSong(null),null);assert.equal(cleanSong({title:"x"}),null);
 const s=cleanSong({parts:{lead:{on:9,slots:[[{s:1,n:70},{s:99,n:70},{s:2,n:"a"}]]}},bpm:9999,style:"__proto__",scale:"constructor"});
 assert.equal(s.bpm,190);assert.equal(s.parts.lead.on,3);assert.equal(s.parts.lead.slots[0].length,1);assert.equal(s.style,"notte");assert.equal(s.scale,"minore");
});
test("an arranged song lasts what was asked and grows",()=>{
 const s=song("festa"),a=arrange(s,60),length=a.length*STEPS*stepTime(s.bpm);
 assert.ok(Math.abs(length-60)<=STEPS*stepTime(s.bpm)/2+.01);assert.ok(a[0].length<a[2].length);
 const e=eventsOf(s,a);assert.ok(e.every((x,i)=>!i||x.t>=e[i-1].t));assert.ok(e.at(-1).t<length);
 for(const p of Object.keys(PARTS))s.parts[p].on=-1;assert.deepEqual(eventsOf(s,arrange(s,60)),[]);
});
test("frequencies: names, bands and advice",()=>{
 assert.equal(noteName(69),"La4");assert.equal(hz(69),440);assert.equal(Math.round(midiOf(261.63)),60);
 const width=rate/8192;
 for(const b of BANDS){const l=bandLevels(spectrum([tone(Math.sqrt(b.from*b.to),2)]),width);assert.equal(BANDS[l.indexOf(Math.max(...l))].id,b.id)}
 for(const t of Object.keys(TARGETS)){
  assert.deepEqual(judge(TARGETS[t].dB,t).wrong,[]);assert.equal(judge(TARGETS[t].dB,t).score,100);
  const boomy=judge(TARGETS[t].dB.map((x,i)=>i===1?x+12:x),t);assert.equal(boomy.wrong[0].id,"bassi");assert.equal(boomy.wrong[0].state,"much");
  const fix=correction(boomy,t);assert.ok(fix[1]<-4&&fix.filter(Boolean).length===1);
  assert.deepEqual(judge(TARGETS[t].dB.map((x,i)=>x+(i===1?12:0)+fix[i]),t).wrong,[]);
 }
 assert.equal(judge(Array(7).fill(-120)),null);
});
test("loudness follows the standard: a 997 Hz tone at -20 dBFS on both sides reads -20 LUFS",()=>{
 const x=tone(997,3,.1);assert.ok(Math.abs(loudness([x,x],rate)+20)<.15,String(loudness([x,x],rate)));
 assert.equal(loudness([new Float32Array(rate),new Float32Array(rate)],rate),null);
 assert.ok(Math.abs(peakOf([x])-.1)<.001);assert.ok(likeness([x,x])>.99);assert.ok(likeness([x,x.map(v=>-v)])<-.99);
});
test("the beat of a click track is found, with its start",()=>{
 for(const [bpm,first] of [[78,.2],[104,.1],[124,.3],[128.5,.05],[150,.12]]){
  const x=new Float32Array(30*rate);for(let b=0;first+b*60/bpm<29.8;b++){const o=Math.round((first+b*60/bpm)*rate);for(let i=0;i<4000;i++)x[o+i]+=(b%2?Math.sin(i*.4):Math.sin(i*.008))*Math.exp(-i/900)}
  const r=findBeat([x],rate);assert.ok(Math.abs(r.bpm-bpm)<.12,bpm+" -> "+r.bpm);
  const off=Math.abs(r.first-first)%(60/r.bpm);assert.ok(Math.min(off,60/r.bpm-off)<.025,bpm+" first "+r.first);
 }
 assert.equal(findBeat([new Float32Array(20*rate)],rate),null);
});
test("opposite sides keep their energy, and match the same sound on one side",()=>{
 const x=tone(1000,2),sum=a=>a.reduce((n,v)=>n+v,0),one=sum(spectrum([x]));
 for(const pair of [[x,x],[x,x.map(v=>-v)]])assert.ok(Math.abs(sum(spectrum(pair))/one-1)<1e-6);
 assert.ok(Math.abs(sum(spectrum([x,new Float32Array(x.length)]))/one-.5)<1e-6);
});
test("swing delays the off-beats only, the same live and in the finished song",()=>{
 assert.equal(late(0,.3,78),0);assert.ok(late(2,.3,78)>.05);assert.equal(late(2,0,78),0);
 const engine=readFileSync(new URL("../public/musica/engine.mjs",import.meta.url),"utf8");assert.match(engine,/late\(step,song\.swing,song\.bpm\)/);
});
test("a loop never runs past the end of the track",()=>{
 assert.deepEqual(fitLoop(2,4,10,.5),[2,4]);assert.deepEqual(fitLoop(9.25,11.25,10,.5),[7.75,9.75]);assert.deepEqual(fitLoop(0,4,1,.5),[0,1]);assert.deepEqual(fitLoop(0,0,1,.5),[0,0]);
});
test("the WAV file has a correct header",()=>{
 const v=new DataView(wav([Float32Array.of(0,1,-1),Float32Array.of(0,2,-2)],rate));
 assert.equal(v.byteLength,56);assert.equal(v.getUint32(24,true),rate);assert.equal(v.getInt16(48,true),32767);assert.equal(v.getInt16(54,true),-32767);
});
