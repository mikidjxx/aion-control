import {serveFrame,clipTick} from "../src/agnes.mjs";
import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {ensureAccounting} from "../manager/accounting.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {strayed,ROLES,PLAN,acts,fill,seriesOf,checkerTask,analystTask,drawingPrompt,motionPrompt} from "../src/studio-roles.mjs";
import {openDesk,addStory,make,practise,stopStory,studioTick,studioSnapshot,setStudioControl,readStudioControl,nextTraining,pick,readMedia,writeMedia,materials,STUDIO_SCHEMA,STAGES,EVERY,DAILY_NEURONS,IMAGE_MODEL} from "../src/studio.mjs";
import {cleanWishes,wishesFor,wishFaults,withWishes} from "../src/studio-wishes.mjs";
import {fromWorkshop,runnerRequest,finalCheck} from "../src/studio-runner.mjs";
import {onRequestGet,onRequestPost,onControlGet,onControlPost} from "../functions/api/studio.js";
const t0=Date.parse("2026-12-26T10:02:00Z");
const battute=Array.from({length:30},(_,i)=>i%4===3?{chi:"",testo:"",azione:"Nina salta sul molo "+(i+1),durata:1.5}:{chi:["Nina","Lumo","Ospite"][i%4],testo:"Drop the glove or fall "+(i+1)});
const good={
 ricercatore:{titolo:"Il guanto spaiato",ospite:{nome:"Rita",aspetto:"a tall woman in her fifties with silver hair and a green raincoat",voce:"f"},perduto:"un guanto rosso",luogo:"il mercato sull'acqua",conflitto:"Rita vuole il guanto prima che il mercato affondi; Nina lo nasconde perché era suo, e ridarlo le costa il ricordo del padre",colpo:"il guanto era di Nina",gancio:"Cercava un guanto, uno solo."},
 sceneggiatore:{titolo:"Il guanto spaiato",battute},
 disegnatore:{scene:battute.map((b,i)=>({inquadratura:["wide shot","close-up","low angle"][i%3],chi:b.chi?[b.chi]:[],disegno:"She walks slowly along the wet market pier while lantern light trembles on dark water behind her "+i,moto:"She turns and runs along the pier while her coat flaps in the wind"}))},
 voce:{musica:{atmosfera:"tenera",tempo:72},righe:battute.map((_,i)=>({ritmo:i%2?1:.95,pausa:.05+i%4/10,suono:i%4?"none":"rain"}))},
 montatore:{scene:battute.map((_,i)=>({movimento:["zoom_in","pan_left","zoom_out","tilt_up"][i%4],effetto:"rain",forza:.08}))},
 pubblicatore:{titolo:"Il guanto che nessuno reclama",descrizione:"Una donna sale sul tram di mezzanotte con una mano nuda. Nina sa bene dove portarla, e forse sa anche il perché. Immagini e voci create con l'IA.",didascalia:"Un guanto, un tram, una domanda.",hashtag:["#anime","#storiebrevi","#tram","#cortometraggio"]}
};
const plan=n=>({titolo:"L'ultimo minuto",mondo:"Una città dove ogni orologio decide l'ora del suo quartiere",protagonisti:[{nome:"Mira",carattere:"testarda",aspetto:"a 17 year old girl with a long black braid and a yellow work apron",voce:"f"},{nome:"Tic",carattere:"timido",aspetto:"a small brass owl robot with round green eyes and tiny wings",voce:"m"}],colori:"teal and gold",filo:"Mira cerca il minuto rubato a suo padre",episodi:Array.from({length:n},(_,i)=>"Mira ripara l'orologio numero "+(i+1)+" e scopre un pezzo della verità")});
// The engines answer by the trade they are asked for; every call moves the clock forward.
function studio({mark=()=>9,ai=null,draft=(_id,value)=>value}={}){
 const db=database();let clock=t0;const calls=[],inputs=[];
 const env={DB:db,AION_STUDIO:"true",AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_EDGE_ZERO_SPEND:"confirmed",AION_EDGE_MODEL:"@cf/google/gemma-4-26b-a4b-it",
  GROQ_API_KEY:"k",AION_GROQ_FREE_VERIFIED:"true",SEALION_API_KEY:"k",AION_SEALION_FREE_VERIFIED:"true",AION_SEALION_MODEL:"s",REQUESTY_API_KEY:"k",AION_REQUESTY_FREE_VERIFIED:"true",AION_REQUESTY_MODEL:"google/gemma-4-31b-it",
  AI:{run:async(model,x)=>{calls.push(model);if(model===IMAGE_MODEL)return ai?.draw?ai.draw(x):{image:"iVBO"+"RAAA".repeat(750)};return {response:JSON.stringify(ai?.look?.()??{voto:9,difetti:[],scritte:false,corpo:false,coerenza:true,composizione:true}),usage:{neurons:12}}}}};
 const fetcher=async(url,init)=>{
  clock+=13000;const q=JSON.parse(init?.body??"{}"),sys=q.messages?.[0].content??"",data=q.messages?JSON.parse(q.messages[1].content):null;let a;calls.push(new URL(url).hostname);
  if(/Due versioni/.test(sys))a={A:6,B:8};else if(/come uno spettatore/.test(sys)){inputs.push({id:"spettatore",data});a={racconto:"Una donna cerca qualcosa sul tram e qualcuno glielo impedisce.",non_chiaro:[{riga:3,motivo:"non risponde alla riga 2"}]}}else if(/Valuta il lavoro/.test(sys)){inputs.push({id:"controllore",data});a={voto:mark(calls.length),difetti:["Più concreto."]}}else if(/Chiave: lezione/.test(sys))a={lezione:"Mostra un gesto preciso invece di spiegare l'emozione."};
  else if(data?.battute?.[0]?.riga)a={difetti:[{riga:2,motivo:"x"}]};else if(data?.video)a={piu_guardato:"A",piu_iscritti:"B",meno_guardato:"C"};
  else if(sys.includes(PLAN.ask))a=plan(data.episodi);else if(/cambiando solo le righe necessarie/.test(sys)){inputs.push({id:"retouch",data});a={modifiche:[{riga:1,testo:"Cut the rope or we drown."},{riga:99,testo:"x"}]}}else if(data?.atto){inputs.push({id:"sceneggiatore",data});a=draft("sceneggiatore",good.sceneggiatore,data);a={...a,battute:a.battute.slice(data.atto*10-10,data.atto*10)}}else{const id=Object.keys(ROLES).find(id=>sys.includes(fill(ROLES[id].ask,data)));inputs.push({id,data});a=draft(id,good[id],data)}
  if(data?.righe_da_fare&&a?.scene){const [from,to]=data.righe_da_fare.match(/\d+/g).map(Number);a={scene:a.scene.slice(from-1,to).map((x,i)=>({riga_copiata:data.righe_da_disegnare[i].copia,...x}))}}
  if(data?.nomi&&a?.battute)a={...a,riassunto:"Mira trova una lancetta.",battute:a.battute.map(b=>({...b,chi:{Nina:"Mira",Lumo:"Tic"}[b.chi]??b.chi}))};
  if(data?.nomi&&a?.scene?.[0]?.chi)a={scene:a.scene.map(x=>({...x,chi:x.chi.map(c=>({Nina:"Mira",Lumo:"Tic"})[c]??c)}))};
  return Response.json({choices:[{message:{content:JSON.stringify(a)}}],usage:{total_tokens:900}});
 };
 const ready=async()=>{await ensureInfrastructure(db);await ensureAccounting(db);await syncIntegrationKnowledge(db);await syncContracts(db);db.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('groq','sealion','requesty')");for(const s of STUDIO_SCHEMA)await db.prepare(s).run()};
 const trained=()=>{for(const id of Object.keys(ROLES))db.sql.prepare("INSERT INTO studio_roles VALUES(?,2,1,'[]','{}',?)").run(id,t0)};
 const begin=()=>{db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('idea','{}',?,?)").run(clock,clock)};
 return {db,env,calls,inputs,fetcher,ready,trained,begin,tick:(x={})=>studioTick(env,{fetcher,clock:()=>clock,now:clock,...x}),later:ms=>{clock+=ms},time:()=>clock};
}
test("every role accepts good work and names what is wrong",()=>{
 const x={copione:{battute},scene:battute,episodi_precedenti:[]};
 for(const [id,r] of Object.entries(ROLES))if(!r.exam)assert.deepEqual(r.check(r.parse(JSON.stringify(good[id]),x),x),[],id);
 assert.throws(()=>ROLES.sceneggiatore.parse("no",x),/invalid_response/);
 assert.match(ROLES.sceneggiatore.check({titolo:"x",battute:[...battute.slice(1),{chi:"Nina",testo:"Sembri Naruto"}]}).join(" "),/altri/);
 assert.match(ROLES.disegnatore.check({scene:good.disegnatore.scene.slice(1)},x).join(" "),/ne servono 30/);
 assert.match(ROLES.ricercatore.check(good.ricercatore,{nomi:[good.ricercatore.ospite.nome]}).join(" "),/uno dei protagonisti/);
 const shifted=good.disegnatore.scene.map((s,i,a)=>({...s,chi:a[(i+1)%a.length].chi}));assert.match(ROLES.disegnatore.check({scene:shifted},x).join(" "),/non si vede chi parla/);
 assert.match(ROLES.pubblicatore.check({...good.pubblicatore,descrizione:"x".repeat(200)}).join(" "),/uso dell'IA/);
 assert.match(ROLES.ricercatore.check(good.ricercatore,{episodi_precedenti:[{titolo:"altro",perduto:"Un guanto rosso"}]}).join(" "),/Ripete/);
});
test("scenes need bodies that act, and practice is about action",()=>{
 const x={copione:{battute}},scene=moto=>({scene:good.disegnatore.scene.map((s,i)=>({...s,moto:typeof moto==="function"?moto(i):moto}))}),stiff=/il corpo resta fermo/;
 const faint="Her pupils dilate and her breath fogs while her hair drifts slowly upward";
 for(const t of [faint,"Her chest rises and falls while rain falls","Mira turns her head left and right","Her fingers curl slowly while rain falls down the window behind her still silhouette","The camera slides slowly toward her as she breathes"])assert.equal(acts(t),false,t);
 for(const t of ["Kael turns and blocks the blow","She falls into the water","Mira steps back","The camera follows him as he leaps toward the far bank","She dives through the smoke and lands"])assert.equal(acts(t),true,t);
 assert.match(ROLES.disegnatore.check(scene(faint),x).join(" "),stiff);
 assert.doesNotMatch(ROLES.disegnatore.check(scene(i=>i%2?faint:"She leaps over the gap and lands on the wet roof"),x).join(" "),stiff);
 assert.doesNotMatch(ROLES.disegnatore.check({scene:scene(faint).scene.map(s=>({...s,chi:[]}))},x).join(" "),stiff);
 for(let s=0;s<6;s++){const d=ROLES.disegnatore.exercise(s),m=ROLES.montatore.exercise(s);assert.ok(d.copione.battute.length>=4&&m.scene.length>=5);assert.ok(ROLES.sceneggiatore.exercise(s).idea.colpo);assert.doesNotMatch(JSON.stringify([d,m]),/nastro|tape/)}
});
test("a script is fast: short lines, silent rows, and the check says which rows to change",()=>{
 const said=v=>ROLES.sceneggiatore.check({titolo:"x",battute:v}).join(" "),long=battute.map((b,i)=>i===2?{...b,testo:"Questa battuta spiega tutto quello che già si vede e non finisce mai"}:b);
 assert.equal(said(battute),"");
 assert.match(said(battute.map((b,i)=>i===1?{...b,testo:"Perché?"}:b)),/Righe non in inglese: 2\./);
 assert.equal(said(battute.map((b,i)=>i===1?{...b,testo:"Follow me, Della. Non-negotiable, Nicolò!"}:b)),"");
 for(let i=0;i<2;i++)for(const b of ROLES.disegnatore.exercise(i+2).copione.battute)assert.doesNotMatch(b.testo,/[àèìòù]|\bche\b/);
 assert.match(said(long),/Troppo lunghe le righe 3: massimo 9/);
 assert.match(said(battute.map((b,i)=>b.testo&&i>1?{...b,testo:"Get back!"}:b)),/riscrivi le righe 3, 5, .* frasi intere da 5 a 8 parole/);
 assert.match(said(battute.slice(0,14)),/Le righe sono 14.*Le righe mute sono 3.*Mancano \d+ parole/);
 assert.match(said(battute.map(b=>b.testo?b:{chi:"Nina",testo:"Corri"})),/Le righe mute sono 0/);
 assert.match(said(battute.map((b,i)=>i>3&&i<7?battute[3]:b)),/Tre righe mute di fila/);
 const v=ROLES.sceneggiatore.parse(JSON.stringify({titolo:"x",battute:[{chi:"",testo:"",azione:"Il ponte crolla",durata:9},{chi:null,testo:null,azione:"Lumo cade"},...battute]}),{});
 assert.deepEqual(v.battute.slice(0,2),[{chi:"",testo:"",azione:"Il ponte crolla",durata:2.5},{chi:"",testo:"",azione:"Lumo cade",durata:1.8}]);
 assert.throws(()=>ROLES.sceneggiatore.parse(JSON.stringify({titolo:"x",battute:[{chi:"",testo:""},...battute]}),{}));
 assert.match(ROLES.voce.check({...good.voce,righe:good.voce.righe.map((r,i)=>({...r,pausa:.5+i%4/10}))},{copione:{battute}}).join(" "),/pause sono lunghe/);
 assert.doesNotMatch(ROLES.voce.check({...good.voce,righe:good.voce.righe.map((r,i)=>({...r,pausa:.5+i%4/10}))},{copione:{battute},richieste_dell_autore:{ritmo:"lento"}}).join(" "),/pause sono lunghe/,"a slow story asked by Master keeps its pauses");
 for(const id of ["disegnatore","voce"])assert.match(fill(ROLES[id].ask,{copione:{battute}}),/esattamente 30,/);
 assert.match(fill(ROLES.montatore.ask,ROLES.montatore.exercise(0)),/esattamente 5,/);
});
test("a long board is drawn up in five-scene batches, with the same rows as the script",async()=>{
 const asked=[],half=(from,n,at=from)=>({scene:good.disegnatore.scene.slice(from,from+n).map((x,i)=>({riga_copiata:battute[at+i].testo||battute[at+i].azione,...x}))});
 const desk={room:()=>true,elapsed:()=>0,ask:async(id,text,input,parse)=>{
  if(id==="controllore")return {value:{mark:9,defects:[]},engine:"critic"};
  asked.push(input.righe_da_fare);const [from,to]=input.righe_da_fare.match(/\d+/g).map(Number);assert.match(text,new RegExp("esattamente "+(to-from+1)+","));
  if(from>1)assert.throws(()=>parse(JSON.stringify(half(from-1,to-from+1,0))),/invalid_response/,"a second part that tells the first lines again");
  assert.equal(input.righe_da_disegnare[0].riga,from);
  return {value:parse(JSON.stringify(half(from-1,to-from+1))),engine:"writer"+asked.length}}};
 const {best}=await make(desk,{},"disegnatore",{copione:{battute},luogo:"x"});
 assert.deepEqual(asked,["da 1 a 5","da 6 a 10","da 11 a 15","da 16 a 20","da 21 a 25","da 26 a 30"]);assert.equal(best.value.scene.length,30);assert.deepEqual(best.hard,[]);
 assert.equal(best.value.scene[29].disegno,good.disegnatore.scene[29].disegno);
});
test("exercises with a known answer are marked by code",()=>{
 for(let s=0;s<40;s++){
  const c=checkerTask(s);assert.ok(c.answer.length>=2);assert.equal(new Set(c.answer.map(a=>a.riga)).size,c.answer.length);
  assert.equal(ROLES.controllore.mark({difetti:c.answer},c.answer),10);assert.equal(ROLES.controllore.mark({difetti:[]},c.answer),0);
  const a=analystTask(s);assert.equal(ROLES.analista.mark(a.answer,a.answer),10);
 }
});
test("ordinary training still practises, studies and practises again",()=>{
 const roles={},order=[];
 for(let n=0;n<24;n++){const x=nextTraining(roles);assert.ok(x.basic);order.push(x.kind);const r=roles[x.role]??={sessions:0,studied:0,updated_at:n};x.kind==="study"?r.studied++:r.sessions++;}
 assert.deepEqual([...new Set(order.slice(0,8)),...new Set(order.slice(8,16)),...new Set(order.slice(16))],["practice","study","practice"]);
 assert.equal(nextTraining(roles).basic,false);
});
test("a practice session lasts a minute, is judged blind and leaves a rule only when the work improved",async()=>{
 const s=studio({mark:n=>n<4?5:9.6});await s.ready();const r=await s.tick();
 assert.equal(r.did,"training");assert.equal(r.kind,"practice");assert.ok(r.seconds>=60,"at least a minute: "+r.seconds);assert.ok(r.rounds>=2);assert.equal(r.counts,true);
 const row=s.db.sql.prepare("SELECT * FROM studio_roles").get();assert.equal(row.sessions,1);
 const one=JSON.parse(s.db.sql.prepare("SELECT detail FROM studio_training").get().detail);
 for(const d of one.rounds)assert.notEqual(d.engine,d.critic,"nobody checks their own work");
 assert.equal(!!r.lesson,r.last>r.first);
});
test("a long session without room for the blind comparison still counts, with the marks of one critic",async()=>{
 const draft={...good.voce,righe:good.voce.righe.slice(0,5).map((x,i)=>({...x,suono:i?"none":"rain"}))};let n=0,room=true;const marks=[5,7,6];
 const desk={room:()=>room,elapsed:()=>0,ask:async role=>{if(role!=="controllore")return {value:draft,engine:"sealion"};const mark=marks[n++];if(n===marks.length)room=false;return {value:{mark,defects:["x"]},engine:"sealion-second"}}};
 const r=await practise({},{},"voce",{desk,session:0});assert.deepEqual([r.rounds,r.first,r.last],[3,5,7]);
});
test("the best draft respects the rules first",()=>{
 const d=(mark,hard=[])=>({mark,hard});assert.equal(pick([d(9,["x"]),d(6),d(7)]).mark,7);assert.equal(pick([d(9,["x"]),d(null)]).mark,null);assert.equal(pick([]),null);
});
test("an episode goes through every stage and waits for its editing",async()=>{
 const s=studio();await s.ready();s.trained();
 s.begin();
 const seen=[];for(let i=0;i<34;i++){const r=await s.tick();if(r.did!=="episode")break;seen.push(r.stage);const reset=r.error==="daily_images_used"?s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='native_draw'").get()?.until_at:0;s.later(Math.max(60000,r.wait??0,(reset??0)-s.time()))}
 assert.deepEqual([...new Set(seen)],STAGES.slice(0,7));
 const e=s.db.sql.prepare("SELECT * FROM studio_episodes").get(),b=JSON.parse(e.body);assert.equal(e.stage,"render");assert.equal(e.title,"Il guanto spaiato");assert.equal(Object.keys(b.disegni).length,30);
 for(const c of Object.values(b.controlli))assert.notEqual(c.scritto_da,c.controllato_da);
 assert.ok(await readMedia(s.db,e.id,"s30"));assert.ok(await readMedia(s.db,0,"ref-Nina"),"the cast is kept for the next episodes");
 assert.equal((await s.tick({idle:false})).did,"nothing","it waits for the workshop");
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");assert.equal((await s.tick({idle:false})).did,"nothing");
 s.later(EVERY);assert.equal((await s.tick({idle:false})).did,"season","after three days a season follows");
});
test("bad work does not pass, and a drawing with letters in it is made again",async()=>{
 const s=studio({mark:()=>4});await s.ready();s.trained();await s.tick();const r=await s.tick();assert.equal(r.moved,null);assert.match(r.error,/sotto il minimo/);
 let n=0;const p=studio({ai:{look:()=>n++===0?{voto:10,difetti:["sign"],scritte:true,corpo:false,coerenza:true,composizione:true}:{voto:9,difetti:[],scritte:false,corpo:false,coerenza:true,composizione:true}}});await p.ready();p.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};p.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);

 for(let i=0;i<8;i++){p.later(30000);await p.tick()}const d=JSON.parse(p.db.sql.prepare("SELECT body FROM studio_episodes").get().body).disegni;assert.equal(d.s01.tries,2);assert.equal(d.s02.tries,1);
});
test("a high score cannot approve a wrong character or composition",async()=>{
 for(const bad of ["coerenza","composizione"]){
  const s=studio({ai:{look:()=>({voto:10,difetti:[],scritte:false,corpo:false,coerenza:true,composizione:true,[bad]:false})}});await s.ready();s.trained();
  s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
  for(let i=0;i<8;i++){const r=await s.tick({idle:false});s.later(600000);if(r.error?.startsWith("image_retry_pending"))break}
  const e=s.db.sql.prepare("SELECT * FROM studio_episodes").get(),d=JSON.parse(e.body).disegni.s01;
  assert.equal(e.stage,"draw");assert.equal(d.approved,false);assert.ok(d.defects.length);assert.equal(await readMedia(s.db,e.id,"s01"),null);
 }
});
test("a script is written in three acts, and an act with the wrong measure is written again",async()=>{
 let bare=true;const s=studio({draft:(id,v,data)=>id==="sceneggiatore"&&data.atto===2&&bare&&!(bare=false)?{...v,battute:v.battute.map(b=>b.testo?{...b,testo:"Go!"}:b)}:v});await s.ready();s.trained();
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify({idea:good.ricercatore}),t0,t0);
 const r=await s.tick();assert.equal(r.moved,"board",JSON.stringify(r));
 const acts=s.inputs.filter(x=>x.id==="sceneggiatore").map(x=>x.data);assert.deepEqual(acts.slice(0,4).map(x=>x.atto),[1,2,2,3]);assert.match(acts[2].misure_da_correggere,/parole dette/);assert.equal(acts[3].scritto_finora.length,20);
 assert.equal(JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body).copione.battute.length,30);
});
test("a script that only reads badly is corrected by line, and the other lines stay",async()=>{
 const marks=[5,8];const s=studio({mark:()=>marks.shift()??9});await s.ready();s.trained();
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify({idea:good.ricercatore}),t0,t0);
 let r;for(let i=0;i<3;i++){r=await s.tick();if(r.moved)break;s.later(200000)}assert.equal(r.moved,"board",JSON.stringify(r));
 const fix=s.inputs.find(x=>x.id==="retouch").data;assert.equal(fix.copione.length,30);assert.deepEqual(fix.difetti_da_correggere,["Più concreto."]);
 const b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body).copione.battute;assert.equal(b[0].testo,"Cut the rope or we drown.");assert.deepEqual(b[1],battute[1]);assert.equal(b.length,30);
});
test("somebody who knows nothing reads the script, and the check hears what was understood",async()=>{
 const s=studio();await s.ready();s.trained();
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify({idea:good.ricercatore}),t0,t0);
 const r=await s.tick();assert.equal(r.moved,"board",JSON.stringify(r));
 const read=s.inputs.find(x=>x.id==="spettatore").data;assert.deepEqual(Object.keys(read),["righe"]);assert.equal(read.righe.length,30);
 assert.match(s.inputs.find(x=>x.id==="controllore").data.letto_da_uno_spettatore.racconto,/Una donna/);
 assert.match(JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body).feedback.script.history[0].seen,/Una donna/);
});
test("a script tells the plot of its episode, with its people and the lines they say there",()=>{
 const x={nomi:["Zeta","Nib","Mad","Zena"],trama_di_questo_episodio:"Zena porta Zeta alla scelta. Mad ha tenuto il posto. Zeta può prendere il lupo o salvare Nib: sceglie Nib. Mad impallidisce e Zena ride. Finale: Nib dice «Finally. I was starving.»"};
 const row=(chi,testo)=>({chi,testo}),bad={battute:[row("Zeta","That wolf is for Zena."),row("Ospite","Finally. I was starving."),{chi:"",testo:"",azione:"Nib afferra il collare"}]};
 const out=strayed(bad,x);assert.equal(out.length,2);assert.match(out[0],/c'è Mad,/);assert.match(out[1],/è Nib a dire/);
 assert.deepEqual(strayed({battute:[...bad.battute,row("Mad","Where did you get that?"),row("Nib","Finally! I was starving.")]},x),[]);
 assert.deepEqual(strayed(bad,{nomi:x.nomi}),[]);
 assert.deepEqual(strayed(bad,{nomi:["Zeta"],trama_di_questo_episodio:"Tobin grida «Run now!»"}),[],"a guest's line is not checked");
});
test("without Workers AI the volunteers of AI Horde draw, a free engine looks, and the queue is not a failure",async()=>{
 const s=studio();await s.ready();s.trained();const asked=[],jobs=new Map();let looks=0,busy=true;
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"true"},img="UklGR"+"RAAA".repeat(750);let resting=true,submissions=0;
 const fetcher=async(url,init)=>{
  const u=new URL(url);
  if(u.pathname.endsWith("/async")){submissions++;if(resting)return Response.json({rc:"TimeoutIP",message:resting==="none"?"Address 2001:db8::7 must rest":"Address 192.0.2.7 is in timeout for 1800 more seconds"},{status:403});const q=JSON.parse(init.body);asked.push(q);if(q.params.width===768)return Response.json({rc:"KudosUpfront"},{status:403});const id=crypto.randomUUID();jobs.set(id,1);return Response.json({id},{status:202})}
  if(u.pathname.includes("/check/"))return Response.json({done:!busy,faulted:false,is_possible:true});
  if(u.pathname.includes("/status/"))return Response.json({done:true,generations:[{img,censored:false}]});
  const q=JSON.parse(init.body);assert.equal(u.hostname,"router.requesty.ai");assert.match(q.messages[1].content[1].image_url.url,/^data:image\/webp;base64,/);
  return Response.json({choices:[{message:{content:JSON.stringify({voto:9,difetti:[],scritte:looks++===0,corpo:false,coerenza:true,composizione:true})}}]});
 };
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 const tick=async()=>{const r=await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});s.later(300000);return r},row=()=>s.db.sql.prepare("SELECT stage,tries,body FROM studio_episodes").get();
 await tick();const refused=s.db.sql.prepare("SELECT error,next_at-updated_at rest FROM studio_episodes").get();
 assert.equal(refused.error,"horde_403 TimeoutIP 30min Address (address) is in timeout for 1800 more seconds","the wait it asked for");assert.equal(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='horde'").get().until_at,t0+1800000);
 const before=submissions;await tick();assert.equal(submissions,before,"no new Horde request before the timeout ends");
 resting="none";s.later(1800000);await tick();
 assert.equal(s.db.sql.prepare("SELECT error FROM studio_episodes").get().error,"horde_403 TimeoutIP 60min Address (address) must rest","the address is never kept");
 resting=false;s.later(3600000);
 for(let i=0;i<14;i++)await tick();
 assert.equal(jobs.size,6,"no more than six wait at once");assert.equal(row().tries,0);assert.equal(row().stage,"draw");
 assert.deepEqual(asked[0].models,["Z-Image-Turbo"]);assert.doesNotMatch(asked[0].prompt,/no text/);assert.equal(asked[1].params.width,576);
 busy=false;let r;for(let i=0;i<40&&row().stage==="draw";i++)r=await tick();
 const b=JSON.parse(row().body);assert.equal(row().stage,"render");assert.equal(r.moved,"render");assert.equal(b.disegni.s01.tries,2,"letters in the picture: made again");assert.equal(b.disegni.s02.tries,1);assert.match(b.controlli.draw.scritto_da,/AI Horde/);assert.equal(b.controlli.draw.controllato_da,"requesty");
 assert.ok(await readMedia(s.db,1,"s30"));
});
test("drawings stop at the free daily share",async()=>{
 const s=studio();await s.ready();s.trained();s.db.sql.prepare("INSERT INTO studio_days VALUES('2026-12-26',?,0)").run(DAILY_NEURONS-50);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 const r=await s.tick();assert.equal(r.error,"daily_images_used");assert.ok(!s.calls.includes(IMAGE_MODEL));assert.equal(s.db.sql.prepare("SELECT next_at FROM studio_episodes").get().next_at,t0+60000);assert.ok(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='native_draw'").get().until_at>Date.parse("2026-12-27T00:00:00Z"));
});
test("portraits made before the free share ends are counted",async()=>{
 const s=studio();await s.ready();s.trained();s.db.sql.prepare("INSERT INTO studio_days VALUES('2026-12-26',?,0)").run(DAILY_NEURONS-150);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 await s.tick();const d=s.db.sql.prepare("SELECT * FROM studio_days").get();assert.equal(d.pictures,1);assert.equal(d.neurons,DAILY_NEURONS-40);
});
test("a pause stops the studio, and two turns never overlap",async()=>{
 const s=studio();await s.ready();s.trained();assert.equal((await studioTick({...s.env,AION_PAUSED:"true"},{now:t0})).did,"nothing");
 s.db.sql.prepare("UPDATE studio_state SET busy_until=?").run(t0+1000);assert.equal((await s.tick()).why,"busy");
});
test("drawings describe the cast in the same words every time",()=>{
 const p=drawingPrompt({inquadratura:"close-up",chi:["Nina","Ospite"],disegno:"She opens a box"},{nome:"Rita",aspetto:"silver hair"});assert.match(p,/teal bob hair/);assert.match(p,/Rita, silver hair/);assert.match(p,/no text/);
 assert.equal(materials("edit",{copione:{battute},tavole:good.disegnatore}).scene.length,30);
});
const PASS="a1".repeat(32),HASH=createHash("sha256").update(PASS).digest("hex");
const givePass=(s,until=t0+3600000)=>s.db.sql.prepare("INSERT OR REPLACE INTO studio_pass VALUES(?,?)").run(HASH,until);
const ask=(pass,body={})=>new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+pass},body:JSON.stringify(body)});
test("only a pass that is known and still valid opens the workshop door",async()=>{
 const s=studio();await s.ready();const open=pass=>fromWorkshop(ask(pass),s.db,t0);
 assert.equal(await open(PASS),false);givePass(s);assert.equal(await open(PASS),true);assert.equal(await open(HASH),false,"the stored hash is no pass");assert.equal(await open("b2".repeat(32)),false);
 givePass(s,t0);assert.equal(await open(PASS),false,"ended");givePass(s,t0+7*3600000);assert.equal(await open(PASS),false,"too long");
});
test("a corrected draft never asks twice with the same words, and the critic knows what the format fixes",async()=>{
 const asked=[],desk={room:()=>true,elapsed:()=>0,ask:async(id,system,input)=>{asked.push({id,system,input});return id==="controllore"?{engine:"b",value:{mark:6,defects:["Ritmo uniforme"]}}:{engine:"a",value:good.voce}}};
 const input={copione:{battute}},previous={value:good.voce,mark:6,hard:[],defects:["Ritmo uniforme"]};
 for(const attempt of [4,6])await make(desk,{},"voce",input,{rounds:2,previous,attempt});
 const mine=asked.filter(x=>x.id==="voce").map(x=>JSON.stringify(x.input));assert.equal(new Set(mine).size,4);
 assert.match(asked.find(x=>x.id==="controllore").system,/una sola per tutto l'episodio/);
});
test("with nothing of Master's waiting the studio plans an adventure season of its own, one at a time",async()=>{
 const s=studio();await s.ready();s.trained();
 assert.deepEqual(await s.tick(),{did:"season",story:1});assert.equal((await s.tick()).did,"plan");
 const row=s.db.sql.prepare("SELECT * FROM studio_stories").get();assert.equal(row.total,8);assert.match(row.idea,/avventura a episodi/);
 const first=await s.tick();assert.equal(first.did,"started");assert.equal(first.story,1);
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");s.later(EVERY);assert.equal((await s.tick()).did,"started");assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,1);
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready';UPDATE studio_stories SET made=8");s.later(EVERY);assert.equal((await s.tick()).did,"season");
 assert.match(s.db.sql.prepare("SELECT idea FROM studio_stories WHERE id=2").get().idea,/Diversa da: L'ultimo minuto/);
});
test("the workshop draws when AION cannot, and only accepted drawings go on",async()=>{
 const s=studio();await s.ready();givePass(s);const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 const call=async x=>(await runnerRequest({env:s.env,request:ask(PASS,x)},{now:t0})).json();
 assert.equal((await call({action:"drawing"})).job,null);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,title,body,created_at,updated_at) VALUES('draw','T',?,?,?)").run(JSON.stringify(body),t0,t0);
 const {job}=await call({action:"drawing"});assert.equal(job.scenes.length,30);assert.ok(job.portraits.some(p=>p.name==="Ospite"));assert.match(job.scenes[0].prompt,/no black bars/);assert.match(job.scenes[0].motion,/coat flaps/);
 const data="A".repeat(5000);
 assert.equal((await call({action:"drawn",episode:1,name:"s99",data})).error,"Invalid picture");assert.equal((await call({action:"portrait",episode:1,who:"Nina"})).error,"No portrait");
 assert.equal((await call({action:"drawn",episode:1,who:"Nina",data})).ok,true);assert.equal((await call({action:"portrait",episode:1,who:"Nina"})).data,data);
 const checks=job.scenes.map(x=>({name:x.name,mark:8,text:false,body:false}));
 assert.equal((await call({action:"drawings",episode:1,by:"chi guarda",checks})).wrong.length,30,"no picture, no approval");
 for(const x of job.scenes)await call({action:"drawn",episode:1,name:x.name,data});
 assert.deepEqual((await call({action:"drawings",episode:1,by:"chi guarda",checks:checks.map((c,i)=>i===3?{...c,text:true}:c)})).wrong,["s04"]);
 assert.equal((await call({action:"drawings",episode:1,checks})).error,"Not accepted","somebody must have looked");
 assert.equal((await call({action:"drawings",episode:1,by:"chi guarda",checks})).stage,"render");assert.equal((await call({action:"job"})).job.scenes.length,30);
 assert.equal((await call({action:"drawn",episode:1,name:"s01",data})).error,"Not waiting for drawings");
});
test("the workshop gets its job, sends the preview and the finished video is checked",async()=>{
 const s=studio();await s.ready();givePass(s);const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore,suono:good.voce,montaggio:good.montatore,uscita:good.pubblicatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,title,body,created_at,updated_at) VALUES('render','T',?,?,?)").run(JSON.stringify(body),t0,t0);await s.db.batch(writeMedia(s.db,1,"s01","B".repeat(2000000)));
 const call=async x=>(await runnerRequest({env:s.env,request:ask(PASS,x)},{now:t0})).json();
 assert.equal((await call({action:"job"})).job.lines.length,30);assert.equal((await call({action:"picture",episode:1,name:"s01"})).data.length,2000000);
 assert.equal((await call({action:"preview",episode:1,part:0,data:"QUJD"})).ok,true);
 const fine={seconds:70,width:1080,height:1920,loudness:-14,peak:-1.5,black:0,silence:1,megabytes:12};assert.deepEqual(finalCheck(fine),[]);
 assert.equal((await call({action:"result",episode:1,report:{...fine,seconds:50}})).stage,"render","too short goes back");
 assert.equal((await call({action:"result",episode:1,report:fine})).stage,"ready");assert.equal((await call({action:"result",episode:1,report:fine})).error,"Not waiting for editing");
 assert.equal((await runnerRequest({env:s.env,request:ask("x",{action:"job"})},{now:t0})).status,401);
 s.db.sql.exec("UPDATE studio_episodes SET stage='render',next_at=0;INSERT OR REPLACE INTO agent_focus(id,focus,updated_at) VALUES(1,'paused','x')");
 assert.equal((await call({action:"job"})).job,null,"the dashboard's pause reaches the workshop");assert.equal((await call({action:"step"})).did,"nothing");
 const get=(q,key="v")=>onRequestGet({env:{...s.env,AION_VIEW_TOKEN:"v"},request:new Request("https://x/api/studio"+q,{headers:{Authorization:"Bearer "+key}})});
 assert.equal((await get("","no")).status,401);assert.equal(await (await get("?episode=1&name=preview")).text(),"QUJD");assert.equal((await get("?episode=1&name=../x")).status,400);
 const snap=await studioSnapshot(s.db,t0);assert.equal(snap.episodes[0].preview,true);assert.equal(snap.roles.length,8);
});
test("the variables fit the paid plan: 128 including manually configured bindings",async()=>{
 // Cloudflare Workers Paid supports 128 text/secret bindings (Free: 64). Snapshot on 2026-12-26: 23 distinct manual-only names. keep_vars preserves them.
 const manualOnly=23,text=(await readFile(new URL("../wrangler.jsonc",import.meta.url),"utf8")).replace(/^\s*\/\/.*$/gm,"");
 const vars=Object.keys(JSON.parse(text).vars);assert.ok(vars.length+manualOnly<=128,vars.length+" configured + "+manualOnly+" observed manual-only bindings");
});
test("translated keys and the guest's own name are understood",()=>{
 const s=ROLES.sceneggiatore.parse(JSON.stringify({title:"T",lines:Array.from({length:6},()=>({who:"Elio",text:"Una frase."}))}),{idea:{ospite:{nome:"Elio"}}});
 assert.equal(s.battute[0].chi,"Ospite");assert.equal(s.titolo,"T");assert.throws(()=>ROLES.sceneggiatore.parse("null",{}));
});
const post=(s,body,key="v")=>onRequestPost({env:{...s.env,AION_VIEW_TOKEN:"v"},request:new Request("https://x/api/studio",{method:"POST",headers:{Authorization:"Bearer "+key},body:JSON.stringify(body)})});
const idea={idea:"Una ragazza ripara orologi che tornano indietro di un minuto",kind:"season",episodes:3};
test("only Master's access can leave an idea, and a wrong one is refused",async()=>{
 const s=studio();assert.equal((await post(s,idea,"no")).status,401);
 for(const x of [{...idea,idea:"corta"},{...idea,kind:"film"},{...idea,episodes:40},{...idea,episodes:"3"},null])assert.equal((await post(s,x)).status,400);
 for(let i=0;i<10;i++)assert.equal((await post(s,idea)).status,200);assert.equal((await post(s,idea)).status,409,"at most ten in line");
 assert.equal((await post(s,{stop:"1 OR 1"})).status,400);assert.equal((await post(s,{stop:1})).status,200);assert.equal((await post(s,idea)).status,200);
});
test("an existing episode blocks new planning, then a season remembers what it told",async()=>{
 const s=studio();await s.ready();
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify({idea:good.ricercatore}),t0,t0);
 await post(s,idea);assert.notEqual((await s.tick()).did,"plan");assert.equal(s.db.sql.prepare("SELECT stage FROM studio_stories WHERE id=1").get().stage,"plan");s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");const p=await s.tick();assert.equal(p.did,"plan");assert.equal(p.moved,"active");
 assert.equal((await s.tick()).did,"training","the episodes wait for the basic training");
 s.db.sql.exec("DELETE FROM studio_roles");s.trained();
 assert.deepEqual(await s.tick(),{did:"started",episode:2,story:1});
 for(let i=0;i<20;i++){const r=await s.tick({idle:false});if(r.moved==="render")break;assert.equal(r.episode,2,"Master's story first");const reset=r.error==="daily_images_used"?s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='native_draw'").get()?.until_at:0;s.later(Math.max(60000,r.wait??0,(reset??0)-s.time()))}
 const b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes WHERE id=2").get().body);assert.equal(b.copione.battute[0].chi,"Mira");assert.ok(await readMedia(s.db,-1,"ref-2"),"the cast of the story is kept");
 assert.equal((await s.tick({idle:false})).did,"nothing","no unrelated episode while editing is pending");
 givePass(s,s.time()+3600000);const job=(await (await runnerRequest({env:s.env,request:ask(PASS,{action:"job"})},{now:s.time()})).json()).job;
 assert.equal(job.label,"L'ultimo minuto · 1");assert.deepEqual(job.cast.map(c=>c.nome),["Mira","Tic"]);
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");
 assert.deepEqual(await s.tick({idle:false}),{did:"started",episode:3,story:1},"the next episode of the same project starts without a three-day production delay");
 const m=materials("idea",{numero:2},[{titolo:"a",perduto:"b",riassunto:"Mira trova una lancetta."}],{id:1,kind:"season",total:3,plan:plan(3)});
 assert.equal(m.stagione.episodio,2);assert.match(m.trama_di_questo_episodio,/numero 2/);assert.deepEqual(m.gia_successo,["Mira trova una lancetta."]);
 const snap=await studioSnapshot(s.db,s.time());assert.equal(snap.stories[0].made,2);assert.equal(snap.stories[0].people[0].drawn,true);assert.equal(snap.episodes[0].story,1);
 await post(s,{stop:1});assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=3").get().stage,"stopped");assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=2").get().stage,"ready");
 s.later(EVERY);assert.deepEqual(await s.tick({idle:false}),{did:"season",story:2},"then the studio plans a season of its own");
});
test("editing that fails for good gives the story its episode back, and a story stopped during a turn stays stopped",async()=>{
 const s=studio();await s.ready();s.trained();givePass(s,s.time()+3600000);
 s.db.sql.prepare("INSERT INTO studio_stories(kind,idea,total,stage,plan,made,created_at,updated_at) VALUES('short','Una idea',1,'active',?,1,?,?)").run(JSON.stringify(PLAN.parse(JSON.stringify(plan(1)))),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,tries,created_at,updated_at) VALUES('render',?,3,?,?)").run(JSON.stringify({storia:1,numero:1}),t0,t0);
 await runnerRequest({env:s.env,request:ask(PASS,{action:"result",episode:1,error:"rotto"})},{now:s.time()});
 const story=()=>({...s.db.sql.prepare("SELECT stage,made,tries FROM studio_stories").get()});assert.deepEqual(story(),{stage:"active",made:0,tries:1});
 s.later(6*3600000);assert.deepEqual(await s.tick({idle:false}),{did:"started",episode:2,story:1});
 let once=true;await studioTick(s.env,{now:s.time(),clock:s.time,idle:false,fetcher:async(...a)=>{if(once){once=false;await stopStory(s.db,1,s.time())}return s.fetcher(...a)}});
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=2").get().stage,"stopped");assert.equal(story().stage,"stopped");
});
test("a failed episode of Master's story remains active after repeated failures",async()=>{
 const s=studio({mark:()=>6});await s.ready();s.trained();
 s.db.sql.prepare("INSERT INTO studio_stories(kind,idea,total,stage,plan,created_at,updated_at) VALUES('short','Una idea',1,'active',?,?,?)").run(JSON.stringify(PLAN.parse(JSON.stringify(plan(1)))),t0,t0);
 assert.equal((await s.tick({idle:false})).did,"started");
 s.db.sql.exec("UPDATE studio_episodes SET tries=11 WHERE stage='idea'");
 const original=s.db.sql.prepare("SELECT id FROM studio_episodes").get().id;
 for(let i=0;i<4;i++){
  await s.tick({idle:false});
  const episode=s.db.sql.prepare("SELECT id,stage FROM studio_episodes").get();
  assert.equal(episode.id,original);assert.equal(episode.stage,"idea");
  assert.equal(s.db.sql.prepare("SELECT COUNT(*) AS n FROM studio_episodes").get().n,1);
  s.later(6*3600000);
 }
 const x=s.db.sql.prepare("SELECT stage,made,tries FROM studio_stories").get();assert.deepEqual({...x},{stage:"active",made:1,tries:0});
});
test("a plan with somebody else's characters or the wrong number of episodes goes back",()=>{
 const p=x=>PLAN.check(PLAN.parse(JSON.stringify(x)),{episodi:3}).join(" ");assert.equal(p(plan(3)),"");assert.match(p(plan(4)),/ne servono 3/);assert.match(p({...plan(3),mondo:"Come in Naruto"}),/altri/);
 const series=seriesOf({id:7,plan:PLAN.parse(JSON.stringify(plan(3)))});assert.equal(series.portraits[1].episode,-7);assert.match(drawingPrompt({inquadratura:"close-up",chi:["Mira"],disegno:"x"},null,series),/teal and gold[^]*black braid/);
});
test("the text minimum is mandatory after previous failures",async()=>{
 const s=studio({mark:()=>6});await s.ready();s.trained();s.begin();
 s.db.sql.exec("UPDATE studio_episodes SET tries=2");
 const r=await s.tick();assert.equal(r.moved,null);assert.match(r.error,/sotto il minimo/);
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"idea");
});
test("three images with hard faults preserve the episode without approving the scene",async()=>{
 const s=studio({ai:{look:()=>({voto:10,difetti:["extra hand"],scritte:false,corpo:true,coerenza:true,composizione:true})}});await s.ready();s.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);
 for(let i=0;i<8;i++){const r=await s.tick({idle:false});s.later(600000);if(r.error?.startsWith("image_retry_pending"))break}
 const e=s.db.sql.prepare("SELECT * FROM studio_episodes").get(),b=JSON.parse(e.body);
 assert.equal(e.stage,"draw");assert.equal(b.disegni.s01.tries,3);assert.equal(b.disegni.s01.approved,false);
 assert.equal(await readMedia(s.db,e.id,"s01"),null);assert.equal(s.db.sql.prepare("SELECT COUNT(*) AS n FROM studio_episodes").get().n,1);
});
test("a vision answer missing hard-fault fields cannot approve a drawing",async()=>{
 const s=studio({ai:{look:()=>({voto:10,difetti:[]})}});await s.ready();s.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);
 await s.tick();s.later(30000);const r=await s.tick();
 assert.equal(r.error,"invalid_response");assert.equal(await readMedia(s.db,1,"s01"),null);
 assert.ok(s.db.sql.prepare("SELECT neurons FROM studio_days").get().neurons>=5*110,"ambiguous inspection still reserves quota");
});
test("an incomplete or nonphysical report is not ready",()=>{
 const fine={seconds:70,width:1080,height:1920,loudness:-14,peak:-1.5,black:0,silence:1,megabytes:12};
 for(const k of Object.keys(fine))assert.notEqual(finalCheck({...fine,[k]:null}).length,0,k);
 for(const k of ["black","silence","megabytes"])assert.notEqual(finalCheck({...fine,[k]:-1}).length,0,k);
});

test("production begins as soon as the researcher is trained, unfinished roles continue learning",async()=>{
 const s=studio();await s.ready();
 s.db.sql.prepare("INSERT INTO studio_roles VALUES(?,2,1,'[]','{}',?)").run("ricercatore",t0);
 s.begin();
 const r=await s.tick();assert.equal(r.stage,"idea");assert.equal(r.moved,"script");
 let snap=await studioSnapshot(s.db,s.time());assert.equal(snap.production.ready,1);assert.equal(snap.production.waiting_for,"sceneggiatore");
 assert.ok(snap.episodes[0].idea);assert.equal(snap.episodes[0].feedback.idea.accepted,true);
 assert.equal(snap.roles.find(x=>x.id==="ricercatore").sessions,2,"production does not inflate learning counts");
 const blocked=await s.tick({idle:false});assert.equal(blocked.did,"training");assert.equal(blocked.role,"sceneggiatore");
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"script");
});
test("a rejected real draft survives its turn, is corrected next turn, and verified improvement becomes a lesson",async()=>{
 let faulty=true;
 const s=studio({draft:(id,value)=>id==="ricercatore"&&faulty?{...value,titolo:"Titolo molto lungo ".repeat(4)}:value});await s.ready();s.trained();
 s.begin();const bad=await s.tick();
 assert.equal(bad.moved,null);assert.match(bad.error,/titolo supera/i);assert.equal(bad.reviewed,true);
 let b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);
 assert.ok(b.feedback.idea.previous.defects.some(x=>x.includes("titolo")));assert.equal(b.feedback.idea.accepted,false);assert.equal(b.idea,undefined);
 const count=b.feedback.idea.versions;faulty=false;
 const due=s.db.sql.prepare("SELECT next_at FROM studio_episodes").get().next_at;
 assert.ok(due>s.time()&&due-s.time()<=60000,"a corrected draft is due at the next minute");
 s.later(due-s.time());
 const fixed=await s.tick();assert.equal(fixed.moved,"script");
 b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);
 assert.ok(s.inputs.some(x=>x.id==="ricercatore"&&x.data?.difetti_da_correggere?.some(v=>v.includes("titolo"))),"previous criticism fed to later turn");
 assert.ok(b.feedback.idea.versions>count);assert.equal(b.feedback.idea.previous,undefined);assert.equal(b.feedback.idea.accepted,true);
 const role=s.db.sql.prepare("SELECT sessions,lessons,engines FROM studio_roles WHERE role='ricercatore'").get();
 assert.equal(role.sessions,2);assert.ok(JSON.parse(role.lessons).some(x=>x.includes("Produzione")&&x.includes("titolo")));assert.ok(Object.keys(JSON.parse(role.engines)).length>0);
 const snapshot=await studioSnapshot(s.db,s.time());assert.ok(snapshot.episodes[0].feedback.idea.lesson);assert.equal(snapshot.episodes[0].feedback.idea.previous,undefined);
});
test("with only SEA-LION awake its second model checks, never writes, and shares its quota",async()=>{
 const seen=[],s=studio();await s.ready();s.trained();s.db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider<>'sealion'");
 const base=s.env,spy=async(url,init)=>{if(String(url).endsWith("/v1/models"))return Response.json({data:[{id:"s"},{id:"aisingapore/Llama-SEA-LION-v3.5-70B-R"}]});const q=JSON.parse(init.body);seen.push([q.model,/Valuta il lavoro/.test(q.messages[0].content)]);return s.fetcher(url,init)};
 s.begin();const r=await studioTick(base,{now:s.time(),clock:s.time,fetcher:spy});assert.equal(r.moved,"script");
 assert.ok(seen.length>1&&seen.every(([m,checks])=>/Llama/.test(m)===checks));
 const b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);assert.deepEqual([b.controlli.idea.scritto_da,b.controlli.idea.controllato_da],["sealion","sealion-second"]);
 assert.equal(s.db.sql.prepare("SELECT SUM(used) n FROM provider_quota WHERE provider='sealion'").get().n,seen.length);
});
test("missing engines are a wait, not twelve rejected versions",async()=>{
 const s=studio();await s.ready();s.trained();s.begin();
 s.db.sql.exec("UPDATE ai_infrastructure SET enabled=0");
 for(let i=0;i<13;i++){const result=await s.tick({idle:false});assert.equal(result.error,"no_engine");s.later(600001)}
 const row=s.db.sql.prepare("SELECT stage,tries FROM studio_episodes").get();assert.equal(row.stage,"idea");assert.equal(row.tries,0);
});

test("studio mode requires authorization, validates commands and persists the selection",async()=>{
 const s=studio();const env={...s.env,AION_VIEW_TOKEN:"v"};
 const request=(body,token="v")=>new Request("https://x/api/studio/control",{method:body===undefined?"GET":"POST",headers:{Authorization:"Bearer "+token},...(body===undefined?{}:{body:JSON.stringify(body)})});
 assert.equal((await onControlGet({env,request:request(undefined,"bad")})).status,401);
 assert.equal((await onControlPost({env,request:request({mode:"learning"},"bad")})).status,401);
 assert.equal((await readStudioControl(s.db)).mode,"auto");
 assert.equal((await onControlPost({env,request:request({mode:"unlimited"})})).status,400);
 assert.equal((await onControlPost({env,request:request({mode:"learning",quota:100000})})).status,400);
 assert.equal((await onControlPost({env,request:request({mode:"learning"})})).status,200);
 const saved=await (await onControlGet({env,request:request()})).json();assert.equal(saved.mode,"learning");
 assert.equal((await setStudioControl(s.db,"learning",saved.updated_at+100)).updated_at,saved.updated_at);
 await s.ready();assert.equal((await studioSnapshot(s.db,t0)).control.mode,"learning");
});
test("learning mode continues training all trained roles and never starts or advances an episode",async()=>{
 const s=studio();await s.ready();s.trained();await setStudioControl(s.db,"learning",t0);
 const result=await s.tick({idle:false,startNow:true});assert.equal(result.did,"training");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_episodes").get().n,0);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('idea','{}',?,?)").run(t0,t0);
 const before=s.db.sql.prepare("SELECT * FROM studio_episodes").get();s.later(300000);
 assert.equal((await s.tick()).did,"training");
 assert.deepEqual(s.db.sql.prepare("SELECT * FROM studio_episodes").get(),before);
});
test("production waits for untrained roles, pause preserves the episode, resume advances",async()=>{
 const s=studio();await s.ready();await setStudioControl(s.db,"production",t0);
 assert.equal((await s.tick()).why,"role_not_ready");assert.equal(s.calls.length,0);
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_training").get().n,0);
 s.trained();s.begin();
 await setStudioControl(s.db,"paused",t0+1);const before=s.db.sql.prepare("SELECT * FROM studio_episodes").get();
 assert.equal((await s.tick()).why,"studio_paused");assert.equal(s.calls.length,0);
 assert.deepEqual(s.db.sql.prepare("SELECT * FROM studio_episodes").get(),before);
 await setStudioControl(s.db,"production",t0+2);
 assert.equal((await s.tick()).moved,"script");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_training").get().n,0);
});
test("no new workshop job during learning or studio pause",async()=>{
 const s=studio();await s.ready();givePass(s);
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore,suono:good.voce,montaggio:good.montatore,uscita:good.pubblicatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,title,body,created_at,updated_at) VALUES('render','T',?,?,?)").run(JSON.stringify(body),t0,t0);
 const job=async()=>(await (await runnerRequest({env:s.env,request:ask(PASS,{action:"job"})},{now:t0})).json()).job;
 assert.ok(await job());await setStudioControl(s.db,"learning",t0);assert.equal(await job(),null);
 await setStudioControl(s.db,"paused",t0);assert.equal(await job(),null);
 await setStudioControl(s.db,"production",t0);assert.ok(await job());
});
test("half of the practice sessions work with techniques from the studies, episodes with none",async()=>{
 const {remember}=await import("../manager/shared-memory.mjs");
 const run=async later=>{
  const s=studio({mark:n=>n<4?5:9.6});s.env.AION_SHARED_MEMORY="yes";await s.ready();s.env.AI=undefined;
  await remember(s.env,[...[1,2,3,4].map(i=>({key:"r"+i,kind:"tecnica",engine:"sealion",text:"Ricercatore: tecnica numero "+i+" per aprire con un mistero"})),{key:"x",kind:"tecnica",engine:"sealion",text:"Montatore: una tecnica di un altro mestiere"}]);
  s.later(later-s.time());await s.tick();return s;
 };
 const even=Math.ceil(t0/600000)*600000,a=await run(even),b=await run(even+300000);
 const notes=s=>JSON.parse(s.db.sql.prepare("SELECT detail FROM studio_training").get().detail).notes;
 assert.equal(notes(a).length,3);assert.ok(notes(a).every(x=>x.startsWith("tecnica numero")));assert.deepEqual(notes(b),[]);
 const work=s=>s.inputs.filter(x=>x.id==="ricercatore");
 assert.ok(work(a).every(x=>x.data.appunti_verificati.length===3));assert.ok(work(b).length&&work(b).every(x=>!x.data.appunti_verificati));
 assert.equal(a.db.sql.prepare("SELECT SUM(used) n FROM ai_shared_memory").get().n,3);
 // The next session gets the one that has not been tried yet.
 const {techniques}=await import("../manager/shared-memory.mjs");assert.deepEqual((await techniques(a.env,"Ricercatore",1,even+1)).map(x=>x.slice(0,16)).length,1);
 assert.equal(a.db.sql.prepare("SELECT COUNT(*) n FROM ai_shared_memory WHERE used=0 AND text LIKE 'Ricercatore%'").get().n,0);
});
test("a close-up describes the face, not trousers and boots",()=>{
 const guest={nome:"Rita",aspetto:"silver hair, grey coat, long trousers, leather boots"},scene={chi:["Ospite"],disegno:"She looks up"};
 const near=drawingPrompt({...scene,inquadratura:"extreme close-up"},guest),far=drawingPrompt({...scene,inquadratura:"wide shot"},guest);
 assert.match(near,/Rita, silver hair, grey coat\. /);assert.match(near,/faces large/);assert.doesNotMatch(near,/trousers|boots/);
 assert.match(far,/long trousers, leather boots/);assert.doesNotMatch(far,/faces large/);
 assert.doesNotMatch(drawingPrompt({inquadratura:"close-up",chi:[],disegno:"A crystal"},null),/faces large/);
 const plain=drawingPrompt({...scene,inquadratura:"close-up"},{nome:"Rita",aspetto:"a silver-haired woman with amber eyes wearing a grey coat and leather boots"});
 assert.match(plain,/silver-haired woman with amber eyes wearing a grey coat\. /);assert.doesNotMatch(plain,/boots/);
});
test("a started season retains focus when a new owner project arrives",async()=>{
 const s=studio();await s.ready();s.trained();
 await s.tick();await s.tick();assert.equal((await s.tick()).story,1);
 await post(s,idea);const r=await s.tick({idle:false});assert.equal(r.episode,1);
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_stories WHERE id=2").get().stage,"plan");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_episodes").get().n,1);
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");s.later(EVERY);
 assert.deepEqual(await s.tick({idle:false}),{did:"started",episode:2,story:1});
});

const wishes={genere:"mistero",tono:"",ritmo:"veloce",ambiente:"  Una città   di orologi ",finale:"Mira ferma il tempo",evita:"",personaggi:[{nome:"Mira Conti",voce:"f",descrizione:"treccia nera, testarda"},{nome:"",voce:"",descrizione:""}],episodi:["Mira trova la lancetta","","Mira affronta il ladro","fuori dal numero"]};
test("the details of an idea are cleaned, and a wrong one is refused with the idea",async()=>{
 const w=cleanWishes(wishes,3);
 assert.deepEqual(w,{genere:"mistero",ritmo:"veloce",ambiente:"Una città di orologi",finale:"Mira ferma il tempo",personaggi:[{nome:"Mira Conti",voce:"f",descrizione:"treccia nera, testarda"}],episodi:[{episodio:1,cosa_succede:"Mira trova la lancetta"},{episodio:3,cosa_succede:"Mira affronta il ladro"}]});
 assert.equal(cleanWishes(undefined,1),null);assert.deepEqual(cleanWishes({personaggi:[{nome:"",voce:"f",descrizione:""}]},1),{personaggi:[{voce:"f"}]},"a voice alone counts");assert.equal(cleanWishes({genere:"",personaggi:[{nome:" "}],episodi:[""]},1),null);
 const s=studio();for(const x of ["x",[],{genere:"altro"},{ambiente:5},{personaggi:[null]},{personaggi:[1,2,3,4].map(()=>({}))},{episodi:"uno"}])assert.equal((await post(s,{...idea,wishes:x})).status,400,JSON.stringify(x));
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM sqlite_master WHERE name='studio_stories'").get().n&&s.db.sql.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,0);
 const full={genere:"avventura",ambiente:"a".repeat(400),finale:"b".repeat(400),evita:"c".repeat(300),personaggi:[1,2,3].map(()=>({nome:"n".repeat(24),voce:"f",descrizione:"d".repeat(300)})),episodi:Array(12).fill("e".repeat(400))};
 assert.equal((await post(s,{idea:"i".repeat(1500),kind:"season",episodes:12,wishes:full})).status,200,"the fullest form fits");
});
test("every role receives its part of the details, and an idea alone works as before",async()=>{
 const w=cleanWishes(wishes,3);
 assert.equal(wishesFor("script",w,1,3).richieste_dell_autore.cosa_succede,"Mira trova la lancetta");assert.equal(wishesFor("script",w,1,3).richieste_dell_autore.finale,undefined);
 assert.equal(wishesFor("script",w,2,3).richieste_dell_autore.cosa_succede,undefined);assert.equal(wishesFor("idea",w,3,3).richieste_dell_autore.finale,"Mira ferma il tempo");
 assert.deepEqual(wishesFor("sound",w).richieste_dell_autore,{ritmo:"veloce"});assert.deepEqual(wishesFor("plan",null),{});assert.equal(withWishes(PLAN,"plan",{}),PLAN);
 assert.deepEqual(wishFaults("plan",plan(3),w),[]);assert.equal(wishFaults("plan",plan(3),{personaggi:[{nome:"Mira",voce:"m"},{nome:"Zeno"},{nome:"Naruto"}]}).length,2);assert.deepEqual(wishFaults("plan",plan(3),{personaggi:[{voce:"f"}]}),[]);assert.equal(wishFaults("plan",{...plan(3),protagonisti:[{nome:"Tic",voce:"m"}]},{personaggi:[{voce:"f"}]}).length,1);
 const slow={righe:[{pausa:1,ritmo:.9},{pausa:.8,ritmo:.9}]};assert.equal(wishFaults("sound",slow,w).length,2);assert.deepEqual(wishFaults("sound",slow,{ritmo:"lento"}),[]);
});
test("the details written in the dashboard reach the engines that plan and write",async()=>{
 const s=studio();await s.ready();s.trained();const bodies=[],fetcher=(url,init)=>{const q=JSON.parse(init?.body??"{}");if(q.messages)bodies.push({sys:q.messages[0].content,data:JSON.parse(q.messages[1].content)});return s.fetcher(url,init)};
 assert.equal((await post(s,{...idea,wishes})).status,200);assert.equal((await post(s,idea)).status,200);
 assert.equal((await s.tick({fetcher})).moved,"active");
 const planned=bodies.find(b=>b.sys.includes(PLAN.ask)&&b.data.idea_ricevuta);assert.equal(planned.data.richieste_dell_autore.genere,"mistero");assert.match(planned.sys,/prevalgono sulle regole generali/);
 assert.ok(bodies.some(b=>/Valuta il lavoro/.test(b.sys)&&/ogni richiesta dell'autore/.test(b.sys)&&b.data.materiale.richieste_dell_autore),"the checker judges them too");
 bodies.length=0;assert.equal((await s.tick({fetcher})).story,1);assert.equal(bodies.length,0,"start the already planned story before planning another");assert.equal(s.db.sql.prepare("SELECT stage FROM studio_stories WHERE id=2").get().stage,"plan");
 bodies.length=0;for(let i=0;i<8;i++){const r=await s.tick({fetcher,idle:false});if(r.moved==="draw")break;s.later(60000)}
 const got=bodies.filter(b=>b.data.richieste_dell_autore).map(b=>b.data.richieste_dell_autore);assert.ok(got.some(x=>x.cosa_succede==="Mira trova la lancetta"));assert.ok(got.some(x=>x.ritmo==="veloce"&&!x.genere),"voice, drawings and editing get the pace");
 const snap=await studioSnapshot(s.db,s.time());assert.equal(snap.stories[1].wishes.ritmo,"veloce");assert.equal(snap.stories[0].wishes,null);
});

test("the film of a close-up never names what is below the shoulders",()=>{
 const series={looks:{Kael:"Kael, 16 years old boy, messy ginger hair, amber eyes, short beige tunic with a brown belt, dark brown long trousers, brown leather boots"}},guest={aspetto:"a stone man"};
 const near=motionPrompt({inquadratura:"close-up",chi:["Kael"],moto:"The boy turns his head."},guest,series),far=motionPrompt({inquadratura:"wide shot",chi:["Kael"],moto:"The boy runs"},guest,series);
 assert.match(near,/ginger hair/);assert.doesNotMatch(near,/belt|trousers|boots/);assert.match(far,/boots/);assert.match(far,/The boy runs\.$/);
 assert.equal(motionPrompt({inquadratura:"close-up",chi:[],moto:""},guest,series),"");
});
test("Hugging Face alone uses the managed clip queue, observes free quota and resumes the same project",async()=>{
 const s=studio();await s.ready();s.trained();const films=new Map(),n=3,mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);let left=0,asked=[];
 const env={...s.env,HF_TOKEN:"hf_secret",VIDEO:{list:async()=>({keys:[...films.keys()].map(name=>({name})),list_complete:true}),put:async(k,v)=>films.set(k,v),get:async k=>films.get(k)??null}};
 const fetcher=async(url,init)=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({base:300,current:left?200:0,runs:{remaining:left,limit:8,resetsAt:new Date(t0+3600000).toISOString()}});
  if(url.endsWith("/upload"))return Response.json(["/tmp/a.jpg"]);if(url.endsWith("/call/generate_video")){asked.push(JSON.parse(init.body).data);return Response.json({event_id:"0123456789"})}
  return new Response(url.includes("/file=")?mp4:'event: complete\ndata: [{"video":{"path":"/tmp/b.mp4"}}]\n\n');
 };
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('move',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:{battute:battute.slice(0,n)},tavole:{scene:good.disegnatore.scene.slice(0,n)},suono:{righe:good.voce.righe.slice(0,n)}}),t0,t0);
 for(let i=1;i<=n;i++)s.db.sql.prepare("INSERT INTO studio_media VALUES(1,?,0,?)").run("s0"+i,"/9j/"+"A".repeat(3000));
 const tick=()=>studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false}),clip=()=>clipTick(env,{fetcher,clock:s.time,now:s.time()}),row=()=>s.db.sql.prepare("SELECT stage,body FROM studio_episodes").get();
 await tick();await clip();assert.equal(asked.length,0);assert.equal(row().stage,"move");
 left=8;s.later(3600000);
 for(let i=0;i<8&&row().stage==="move";i++){await clip();await tick();s.later(60000)}
 assert.equal(films.size,n);assert.equal(row().stage,"render");assert.equal(JSON.parse(row().body).controlli.move.scene_ferme,0);
 assert.ok(asked.every(d=>d[4]>=2&&d[4]<=4));assert.match(asked[0][1],/^Cinematic 2D cartoon/);
});
test("Hugging Face draws with the portraits, a free engine looks, and a drawing nobody saw is not made twice",async()=>{
 const s=studio();await s.ready();s.trained();const n=good.disegnatore.scene.length,picture=new Uint8Array(6000);picture.set([0xff,0xd8,0xff,0xe0]);let turns=0,looks=0,minutes=true;
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"false",HF_TOKEN:"hf_secret",VIDEO:{list:async()=>({keys:[],list_complete:true}),put:async()=>{},get:async()=>null}};
 const fetcher=async(url,init)=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({current:300,base:300,runs:{remaining:99,limit:99}});
  if(url.endsWith("/upload"))return Response.json(["/tmp/r.jpg"]);if(url.endsWith("/call/infer")){turns++;return Response.json({event_id:"0123456789"})}
  if(url.includes("/call/infer/"))return new Response(minutes?'event: complete\ndata: [{"path":"/tmp/out.jpg"},1]\n\n':'event: error\ndata: "You have exceeded your GPU quota. Try again in 2:00:00"\n\n');
  if(url.includes("/file="))return new Response(picture);
  if(++looks===2)return Response.json({choices:[{message:{content:"I cannot see it"}}]});
  return Response.json({choices:[{message:{content:JSON.stringify({voto:9,difetti:[],scritte:looks===1,corpo:false,coerenza:true,composizione:true})}}]})};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 const tick=()=>studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false}),row=()=>s.db.sql.prepare("SELECT stage,tries,error,next_at-updated_at rest,body FROM studio_episodes").get();
 for(let i=0;i<60&&row().stage==="draw";i++){
  if(i===3){minutes=false;for(let k=0;k<6&&!/exceeded/.test(row().error);k++){await tick();if(!/exceeded/.test(row().error))s.later(300000)}assert.match(row().error,/exceeded/);assert.equal(row().rest,60000);assert.ok(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='hf_draw'").get().until_at>=s.time()+2*3600000);assert.equal(row().tries,0);minutes=true;s.later(3*3600000)}
  await tick();s.later(300000);
 }
 const b=JSON.parse(row().body),people=new Set(good.disegnatore.scene.flatMap(x=>x.chi)).size;assert.equal(row().stage,"move",row().error);assert.match(b.controlli.draw.scritto_da,/FLUX/);
 assert.equal(b.disegni.s01.tries,2,"letters in the picture: made again");assert.ok(turns<=n+people+2,"no drawing made twice for want of a look: "+turns);
});
test("after eight versions a correct camera plan passes with a 6, and only when the scenes move by themselves",async()=>{
 for(const [versions,moving,stage] of [[8,true,"meta"],[7,true,"edit"],[8,false,"edit"]]){
  const s=studio({mark:()=>6});await s.ready();s.trained();if(moving)Object.assign(s.env,{HF_TOKEN:"hf_secret",VIDEO:{}});
  s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('edit',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore,suono:good.voce,feedback:{edit:{versions}}}),t0,t0);
  await s.tick();assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,stage,versions+" "+moving);
 }
});
test("a story whose faces Master chooses is not drawn before the portraits are there",async()=>{
 const s=studio();await s.ready();s.trained();const env={...s.env,AI:undefined,HF_TOKEN:"hf_secret",VIDEO:{}};let calls=0;
 const own={...plan(3),attendi_ritratti:true},tavole=structuredClone(good.disegnatore);for(const x of tavole.scene)x.chi=[own.protagonisti[0].nome];
 s.db.sql.prepare("INSERT INTO studio_stories(id,kind,idea,total,stage,plan,made,created_at,updated_at) VALUES(9,'season','x',3,'active',?,1,?,?)").run(JSON.stringify(own),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({storia:9,numero:1,idea:good.ricercatore,copione:good.sceneggiatore,tavole}),t0,t0);
 await studioTick(env,{fetcher:async()=>{calls++;return new Response("",{status:503})},clock:s.time,now:s.time(),idle:false});
 const e=s.db.sql.prepare("SELECT stage,tries,error,next_at-updated_at rest FROM studio_episodes").get();
 assert.equal(calls,0,"no free minute spent");assert.match(e.error,/waiting_for_portrait/);assert.equal(e.stage,"draw");assert.equal(e.tries,0);assert.ok(e.rest>=1800000);
});
test("the workshop asks for a picture with references, and a refusal says why without the key",async()=>{
 const s=studio();await s.ready();givePass(s);const picture=new Uint8Array(6000);picture.set([0xff,0xd8,0xff,0xe0]);let sent,broken=false;
 const fetcher=async(url,init)=>{
  if(url.endsWith("/upload"))return Response.json(["/tmp/r.jpg"]);if(url.endsWith("/call/infer")){sent=JSON.parse(init.body).data;return Response.json({event_id:"0123456789"})}
  if(url.includes("/file="))return new Response(picture);
  return new Response(broken?'event: error\ndata: "hf_secret quota"\n\n':'event: complete\ndata: [{"path":"/tmp/out.jpg"},1]\n\n')};
 const call=async x=>{const r=await runnerRequest({env:{...s.env,HF_TOKEN:"hf_secret"},request:ask(PASS,x)},{now:t0,fetcher});return {status:r.status,...await r.json()}};
 const ref=Buffer.from(picture).toString("base64"),made=await call({action:"paint",prompt:"A small dinosaur in the rain",refs:[ref],seed:4});
 assert.equal(made.status,200);assert.ok(made.data.startsWith("/9j/"));assert.equal(sent[0],"A small dinosaur in the rain");assert.equal(sent[1].length,1);
 assert.equal((await call({action:"paint",prompt:"x",refs:["no"]})).status,400);
 broken=true;const bad=await call({action:"paint",prompt:"x"});assert.equal(bad.status,502);assert.doesNotMatch(JSON.stringify(bad),/hf_secret/);
});
test("a scene left to Agnes AI is asked for by the clock, waits while the queue is full, and its clip is kept",async()=>{
 const s=studio();await s.ready();givePass(s);const films=new Map(),mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);let sent,answer="full",asks=0;
 const env={...s.env,AGNES_API_KEY:"sk-secret",VIDEO:{list:async()=>({keys:[...films.keys()].map(name=>({name})),list_complete:true}),put:async(k,v)=>films.set(k,v),get:async k=>films.get(k)??null}},data="/9j/"+"A".repeat(3000);
 const fetcher=async(url,init)=>{
  if(url.startsWith("https://files.example/"))return new Response(mp4);
  if(init.method==="POST"){asks++;if(answer==="full")return new Response('{"code":"video_queue_full"}',{status:503});if(answer==="money")return new Response("no credit",{status:402});sent=JSON.parse(init.body);return Response.json({video_id:"video_1"})}
  return Response.json(answer==="done"?{status:"completed",url:"https://files.example/a.mp4"}:{status:"queued"})};
 const call=async x=>{const r=await runnerRequest({env,request:ask(PASS,x)},{now:t0});return {status:r.status,...await r.json()}},jobs=async()=>(await call({action:"agnes_jobs",episode:-2})).jobs,tick=now=>clipTick(env,{now,clock:()=>now,fetcher,origin:"https://a.example"});
 assert.equal((await tick(t0)).did,"nothing","no table yet");
 assert.equal((await call({action:"agnes_queue",episode:-2,name:"s03",data,prompt:"It runs."})).ok,true);assert.equal((await call({action:"agnes_queue",episode:-2,name:"s03",data:"no",prompt:"x"})).status,400);
 assert.equal((await tick(t0)).did,"full");assert.equal((await tick(t0+59999)).did,"nothing","not before a full minute");
 assert.equal((await jobs())[0].tries,0);assert.equal(asks,1);
 // Two clocks that overlap ask only once, and Hugging Face does not take a scene that Agnes AI is being asked for.
 answer="wait";const both=await Promise.all([tick(t0+300000),clipTick({...env,HF_TOKEN:"hf_secret"},{now:t0+300000,clock:()=>t0+300000,fetcher:async(url,init)=>/hugging|hf\.space/.test(url)?Response.json({base:300,current:0,runs:{remaining:0}}):fetcher(url,init),origin:"https://a.example"})]);
 assert.deepEqual(both.map(x=>x.did).sort(),["asked","nothing"]);assert.equal(asks,2);
 // A finished clip that finds no room waits, and is not made again.
 const list=env.VIDEO.list;env.VIDEO.list=async()=>({keys:[],list_complete:false});answer="done";assert.equal((await tick(t0+360000)).did,"no_room");assert.deepEqual([(await jobs())[0].state,(await jobs())[0].tries],["making",0]);
 env.VIDEO.list=list;s.db.sql.exec("UPDATE studio_clip_jobs SET next_at=0");answer="wait";assert.equal((await tick(t0+361000)).did,"making");
 const at=now=>serveFrame({env,request:new Request(sent.first_frame)},now),open=await at(t0+301000);assert.equal(open.status,200);assert.equal(open.headers.get("Content-Type"),"image/jpeg");assert.equal((await at(t0+4*3600000)).status,404);
 answer="done";assert.equal((await tick(t0+420000)).did,"ready");assert.equal(films.get("clip:-2:s03").length,6000);assert.equal((await jobs())[0].state,"ready");assert.equal((await tick(t0+480000)).did,"nothing");
 await call({action:"agnes_queue",episode:-2,name:"s01",data,prompt:"x"});await call({action:"agnes_queue",episode:-2,name:"s02",data,prompt:"x"});
 answer="money";assert.equal((await tick(t0+540000)).did,"stopped");assert.equal((await tick(t0+600000)).did,"nothing","a request for money stops the service");
 // Hugging Face takes over: its turns are counted first, and the scenes already made are not made again.
 let turns=0;const asked=[];
 const hf=async(url,init)=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({base:300,current:200,resetsAt:null,runs:{used:8-turns,limit:8,remaining:turns,resetsAt:new Date(t0+2*3600000).toISOString()}});
  assert.doesNotMatch(url,/agnes/);
  if(url.endsWith("/upload"))return Response.json(["/tmp/a.jpg"]);if(url.endsWith("/call/generate_video")){turns--;asked.push(JSON.parse(init.body).data[1]);return Response.json({event_id:"0123456789"})}
  return new Response(url.includes("/file=")?mp4:'event: complete\ndata: [{"video":{"path":"/tmp/b.mp4"}}]\n\n')};
 const go=now=>clipTick({...env,HF_TOKEN:"hf_secret"},{now,clock:()=>now,fetcher:hf});
 assert.equal((await go(t0+660000)).did,"nothing","no turns left");turns=8;assert.equal((await go(t0+720000)).did,"nothing","it rests until the stated time");
 assert.equal((await go(t0+2*3600000)).did,"ready");assert.equal((await go(t0+2*3600000+60000)).did,"ready");assert.equal((await go(t0+2*3600000+120000)).did,"nothing");
 assert.equal(asked.length,2);assert.deepEqual([...films.keys()].sort(),["clip:-2:s01","clip:-2:s02","clip:-2:s03"]);
});

test("owner chat idempotent project uses real Studio queue and one original brief across role materials",async()=>{
 const s=studio();await s.ready();
 const brief="Velociraptor nella grotta, finale sull'occhio animato";
 const args={idea:brief,kind:"short",episodes:1,requestId:"raptor-integration-001"};
 const id=await addStory(s.db,args,s.time());
 assert.equal(await addStory(s.db,args,s.time()),id);
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,1);
 const result=await s.tick();assert.equal(result.did,"plan");assert.equal(result.story,id);
 const story={id,idea:brief,kind:"short",total:1,plan:plan(1)};
 const b={numero:1,idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 for(const stage of ["idea","script","board","sound","edit","meta"]){
  const m=materials(stage,b,[],story);
  assert.equal(m.progetto_condiviso.brief_originale,brief);
  assert.equal(m.progetto_condiviso.id,id);
 }
});

test("temporary provider outage cannot kill a queued story plan",async()=>{
 const s=studio();await s.ready();s.trained();await addStory(s.db,{idea:"Una nuova storia con un mistero",kind:"short"},t0);
 s.db.sql.exec("UPDATE ai_infrastructure SET enabled=0");
 for(let i=0;i<13;i++){const r=await s.tick({idle:false});assert.equal(r.did,"plan");assert.equal(r.error,"no_engine");s.later(600001)}
 let row=s.db.sql.prepare("SELECT stage,tries FROM studio_stories").get();
 assert.deepEqual({...row},{stage:"plan",tries:0});
 s.db.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('groq','sealion','requesty')");
 assert.equal((await s.tick({idle:false})).moved,"active");
 assert.equal((await s.tick({idle:false})).did,"started");
 assert.equal(s.db.sql.prepare("SELECT made FROM studio_stories").get().made,1);
});
test("an older unfinished episode remains eligible after thirty newer completed episodes",async()=>{
 const s=studio();await s.ready();s.trained();s.begin();
 const insert=s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('ready','{}',?,?)");
 for(let i=0;i<31;i++)insert.run(t0+i+1,t0+i+1);
 const result=await s.tick({idle:false});
 assert.equal(result.episode,1);assert.equal(result.moved,"script");
});

test("finishing a newer episode cannot delete an older unfinished episode's pictures",async()=>{
 const s=studio();await s.ready();s.trained();givePass(s);
 s.db.sql.prepare("INSERT INTO studio_episodes(id,stage,body,created_at,updated_at) VALUES(1,'render','{}',?,?)").run(t0,t0);
 s.db.sql.prepare("INSERT INTO studio_episodes(id,stage,body,created_at,updated_at) VALUES(20,'render','{}',?,?)").run(t0,t0);
 await s.db.batch(writeMedia(s.db,1,"s01","QUJD"));
 const report={seconds:75,width:1080,height:1920,loudness:-14,peak:-1,black:0,silence:0,megabytes:2};
 const res=await runnerRequest({env:s.env,request:ask(PASS,{action:"result",episode:20,report})},{now:t0});
 assert.equal((await res.json()).stage,"ready");assert.equal(await readMedia(s.db,1,"s01"),"QUJD");
});

test("a draft waiting for a reviewer is reviewed from its checkpoint without another generation",async()=>{
 const input={copione:{battute}},author={value:good.voce,engine:"writer",engines:["writer","coauthor"],mark:null,hard:[],defects:[]};
 const asks=[];
 const desk={room:()=>true,elapsed:()=>0,ask:async(role,system,data,parse,options)=>{
  asks.push({role,options});assert.equal(role,"controllore","no new writer call");
  return {engine:"reviewer",value:{mark:9,defects:[]}};
 }};
 const result=await make(desk,{},"voce",input,{previous:author,attempt:1});
 assert.deepEqual(asks[0].options.avoid,["writer","coauthor"]);
 assert.equal(asks.length,1);assert.equal(result.best.mark,9);assert.equal(result.best.resumed,true);
 assert.deepEqual(result.best.engines,author.engines);
});
test("a checkpoint cannot be approved by one of its original authors",async()=>{
 const desk={room:()=>true,elapsed:()=>0,ask:async()=>({engine:"coauthor",value:{mark:10,defects:[]}})};
 const previous={value:good.voce,engine:"writer",engines:["writer","coauthor"],mark:null,hard:[],defects:[]};
 const r=await make(desk,{},"voce",{copione:{battute}},{previous});
 assert.equal(r.best.mark,null);assert.equal(r.best.critic,null);
});

test("an unavailable HF image route hands pending work to Horde without re-submitting its jobs",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"true",HF_TOKEN:"hf_secret",VIDEO:{}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 let hf=0,submissions=0,polls=0;
 const fetcher=async(url,init={})=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({current:300,base:300,runs:{remaining:8,limit:8}});
  if(url.includes("hf.space")){hf++;if(url.endsWith("/call/infer"))return Response.json({event_id:"0123456789"});return new Response('event: error\ndata: "You have exceeded your GPU quota. Try again in 2:00:00"\n\n')}
  if(url.includes("aihorde.net")&&url.endsWith("/async")){submissions++;return Response.json({id:"00000000-0000-0000-0000-"+String(submissions).padStart(12,"0")},{status:202})}
  if(url.includes("aihorde.net")&&url.includes("/check/")){polls++;return Response.json({done:false})}
  throw Error("unexpected request "+url);
 };
 const tick=()=>studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});
 const first=await tick();assert.ok(first.error);assert.equal(submissions,0,"no same-turn fallback");const prior=hf;
 s.later(300000);await tick();assert.equal(submissions,1);assert.equal(hf,prior);
 s.later(300000);await tick();assert.ok(polls>=1);assert.equal(hf,prior);
 assert.equal(s.db.sql.prepare("SELECT tries FROM studio_episodes").get().tries,0);
});

test("long ZeroGPU quota exhaustion hands all remaining scenes to the configured workshop after the managed queue deadline without repeated requests",async()=>{
 const s=studio();await s.ready();s.trained();const clips=new Map(),num=3;
 const b={idea:good.ricercatore,copione:{battute:battute.slice(0,num)},tavole:{scene:good.disegnatore.scene.slice(0,num)},suono:{righe:good.voce.righe.slice(0,num)}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('move',?,?,?)").run(JSON.stringify(b),t0,t0);
 for(let i=1;i<=num;i++)s.db.sql.prepare("INSERT INTO studio_media VALUES(1,?,0,?)").run("s0"+i,"/9j/"+"A".repeat(3000));
 const cached=new Uint8Array(6000);cached.set(new TextEncoder().encode("ftyp"),4);clips.set("clip:1:s01",cached);
 const env={...s.env,MODAL_TOKEN_SECRET:"test",HF_TOKEN:"hf_secret",VIDEO:{list:async()=>({keys:[...clips.keys()].map(name=>({name})),list_complete:true}),put:async(k,v)=>clips.set(k,v),get:async k=>clips.get(k)??null}};
 let generated=0;const fetcher=async url=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({base:300,current:0,runs:{remaining:0,limit:8,resetsAt:new Date(t0+3*3600000).toISOString()}});
  if(url.endsWith("/upload"))return Response.json(["/tmp/a.jpg"]);
  if(url.endsWith("/call/generate_video")){generated++;return Response.json({event_id:"0123456789"})}
  return new Response('event: error\ndata: "You have exceeded your GPU quota. Try again in 3:00:00"\n\n');
 };
 const x=await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});await clipTick(env,{fetcher,clock:s.time,now:s.time()});s.later(2*3600000);await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});const row=s.db.sql.prepare("SELECT stage,body FROM studio_episodes").get(),body=JSON.parse(row.body);
 assert.equal(generated,0);assert.equal(x.recovered,1);assert.equal(row.stage,"render");assert.equal(body.mosse.s01.done,true);
 assert.equal(body.mosse.s02.source,"camera_2d");assert.equal(body.mosse.s03.source,"camera_2d");
 assert.equal(body.controlli.move.scene_camera_2d,2);
});
test("missing pictures return to drawing instead of silently attempting an incomplete render",async()=>{
 const s=studio();await s.ready();s.trained();
 const b={idea:good.ricercatore,copione:{battute:battute.slice(0,1)},tavole:{scene:good.disegnatore.scene.slice(0,1)},disegni:{s01:{done:true,approved:true}},controlli:{draw:{voto:9}}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('move',?,?,?)").run(JSON.stringify(b),t0,t0);
 const env={...s.env,HF_TOKEN:"hf_secret",VIDEO:{}};
 const r=await studioTick(env,{fetcher:()=>assert.fail("no external request"),clock:s.time,now:s.time(),idle:false});
 assert.equal(r.moved,"draw");const row=s.db.sql.prepare("SELECT stage,body FROM studio_episodes").get();
 assert.equal(row.stage,"draw");assert.equal(JSON.parse(row.body).disegni.s01,undefined);
});

test("storage pressure reclaims only tracked clips from published films",async()=>{
 const {reserveClipStorage,videoCapacity,CLIP_BYTES}=await import("../src/studio-kv-budget.mjs");
 const {RELEASE_SCHEMA}=await import("../src/studio-release.mjs");
 const s=studio();await s.ready();await s.db.batch(RELEASE_SCHEMA.map(q=>s.db.prepare(q)));
 const kv=new Map(),deleted=[],env={DB:s.db,VIDEO:{list:async()=>({keys:[...kv.keys()].map(name=>({name})),list_complete:true}),delete:async key=>{deleted.push(key);kv.delete(key)}}};
 await videoCapacity(env,t0);
 s.db.sql.exec("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(1,'published',2000,'published',0),(2,'awaiting',2000,'waiting',0)");
 const insert=s.db.sql.prepare("INSERT INTO studio_clip_storage VALUES(?,?,?)");
 for(let i=1;i<=15;i++){const name=i===1?"clip:1:s01":"clip:2:s"+String(i).padStart(2,"0");insert.run(name,CLIP_BYTES,t0+86400000);kv.set(name,1)}
 assert.equal(await reserveClipStorage(env,"clip:3:s01",t0),true);
 assert.deepEqual(deleted,["clip:1:s01"]);assert.ok(kv.has("clip:2:s02"));
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_clip_storage WHERE key='clip:1:s01'").get().n,0);
 assert.equal(await reserveClipStorage(env,"clip:3:s02",t0),false,"a waiting film is not eligible for cleanup");
});


test("production works directly on the assigned episode with no rotating training",async()=>{
 const s=studio();await s.ready();await setStudioControl(s.db,"production",t0);s.begin();
 const result=await s.tick();assert.equal(result.did,"episode");assert.equal(result.role,"ricercatore");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_training").get().n,0);
});

test("Studio skips oversized Groq without a reservation and sends the next route",async()=>{
 const s=studio();await s.ready();
 s.db.sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider NOT IN ('groq','requesty')");
 const sent=[];
 const desk=await openDesk(s.env,{}, {clock:s.time,fetcher:async(url)=>{sent.push(new URL(url).hostname);return Response.json({choices:[{message:{content:"ok"}}]})}});
 const w=await desk.ask("disegnatore","test",{data:"é".repeat(4000)},raw=>raw);
 assert.equal(w.engine,"requesty");assert.equal(sent.length,1);assert.ok(desk.misses.some(m=>m.engine==="groq"&&m.why==="input_too_large"));
 assert.equal(s.db.sql.prepare("SELECT used FROM provider_quota WHERE provider='groq'").get(),undefined);
 assert.equal(s.db.sql.prepare("SELECT used FROM provider_quota WHERE provider='requesty'").get().used,1);
 const small=await desk.ask("disegnatore","test",{data:"short"},raw=>raw);
 assert.equal(small.engine,"requesty","successful fallback remains sticky");
 const fresh=await openDesk(s.env,{}, {clock:s.time,fetcher:async()=>Response.json({choices:[{message:{content:"ok"}}]})});
 assert.equal((await fresh.ask("disegnatore","test",{data:"short"},raw=>raw)).engine,"groq","size rejection does not blacklist the provider");
});
test("Studio never proposes the Cloudflare alias without the AI binding",async()=>{
 const s=studio();await s.ready();s.db.sql.exec("UPDATE ai_infrastructure SET enabled=0; UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider='cloudflare'");
 const desk=await openDesk({...s.env,AI:undefined},{},{clock:s.time,fetcher:async()=>assert.fail("no outbound request")});
 assert.equal(await desk.ask("disegnatore","test",{},raw=>raw),null);
 assert.equal(desk.blocker(),"no_engine");assert.deepEqual(desk.misses,[]);
});
test("oversized boards shrink, preserve variable checkpoints and resume at the next row",async()=>{
 const input={copione:{battute},luogo:"x"};let seen=[],sizeRejected=false,stop=false;
 const desk={room:()=>true,elapsed:()=>0,sizeRejected:()=>sizeRejected,ask:async(id,text,data,parse,opts)=>{
  sizeRejected=false;
  if(id==="controllore"){assert.ok(opts.avoid.includes("writer"));return {value:{mark:9,defects:[]},engine:"critic"};}
  const [from,to]=data.righe_da_fare.match(/\d+/g).map(Number);seen.push([from,to]);assert.ok(data.contesto_narrativo.split("\n").length<=to-from+5);
  if(stop)return null;
  if(to-from+1>2){sizeRejected=true;return null;}
  return {value:parse(JSON.stringify({scene:good.disegnatore.scene.slice(from-1,to).map((x,i)=>({...x,riga_copiata:data.righe_da_disegnare[i].copia}))})),engine:"writer"};
 }};
 const original=desk.ask;desk.ask=async(...args)=>{const w=await original(...args);if(w&&args[0]==="disegnatore")stop=true;return w};
 const first=await make(desk,{},"disegnatore",input);
 assert.deepEqual(first.partial.batches,[2]);assert.equal(first.partial.scene.length,2);
 stop=false;desk.ask=original;seen=[];
 const next=await make(desk,{},"disegnatore",input,{partial:first.partial});
 assert.equal(seen[0][0],3);assert.equal(next.best.mark,9);assert.equal(next.best.value.scene.length,30);
 assert.deepEqual(next.best.value.scene.slice(0,2),first.partial.scene);
});

test("spare creative lane only advances eligible existing shorts",async()=>{
 const {spareCreativeEpisode}=await import("../src/studio-focus.mjs");
 const stories=[{id:1,kind:"season"},{id:2,kind:"short"},{id:3,kind:"short"},{id:4,kind:"short"}];
 const ep=(id,stage,next_at=0)=>({id,stage,next_at,body:{storia:id}});
 const primary={episode:1,stage:"draw"};
 const episodes=[ep(1,"draw"),ep(2,"script",t0+1),ep(3,"board"),ep(4,"idea")];
 assert.equal(spareCreativeEpisode(episodes,stories,primary,t0)?.id,3);
 assert.equal(spareCreativeEpisode(episodes,stories,primary,t0,()=>false),null);
 assert.equal(spareCreativeEpisode([ep(1,"draw"),ep(2,"render"),ep(3,"move"),ep(4,"idea")],stories,primary,t0),null);
 assert.equal(spareCreativeEpisode(episodes,stories,null,t0),null);
});

test("Horde IP timeout is surfaced without retrying the submission",async()=>{
 const {askHorde}=await import("../src/horde-draw.mjs");
 let calls=0;
 const fetcher=async()=>{calls++;return new Response(JSON.stringify({rc:"TimeoutIP",message:"Due to abuse prevention, your IP address has been put into timeout."}),{status:403})};
 await assert.rejects(askHorde("original cartoon landscape",{seed:1,fetcher}),e=>e.message==="horde_403"&&e.rc==="TimeoutIP"&&e.rest===3600000);
 assert.equal(calls,1);
});
test("Horde rate limit does not retry the submission",async()=>{
 const {askHorde}=await import("../src/horde-draw.mjs");
 let calls=0;
 await assert.rejects(askHorde("original cartoon landscape",{seed:1,fetcher:async()=>{calls++;return new Response(JSON.stringify({rc:"RateLimited",message:"Too many requests"}),{status:429})}}),e=>e.message==="horde_429");
 assert.equal(calls,1);
});

test("shared Studio provider cooldown persists and cannot be shortened",async()=>{
 const db=database();
 await db.batch(STUDIO_SCHEMA.map(sql=>db.prepare(sql)));
 const save=until=>db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind("horde",until).run();
 await save(t0+3600000);
 await save(t0+60000);
 const read=()=>db.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider=?").bind("horde").first();
 assert.equal((await read()).until_at,t0+3600000);
 await save(t0+7200000);
 assert.equal((await read()).until_at,t0+7200000);
 assert.equal(await db.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider=?").bind("huggingface").first(),null);
});

test("Horde cooldown routes to HF even with pending jobs, preserving reference restrictions",async()=>{
 const {useHordeDraw}=await import("../src/studio.mjs");
 const base={horde:true,reference:false,pending:true,hf:true,now:t0,route:{horde_until:t0+3600000,horde_blocked_until:t0+60000}};
 assert.equal(useHordeDraw(base),false);
 assert.equal(useHordeDraw({...base,now:t0+60000}),true);
 assert.equal(useHordeDraw({...base,reference:true}),false);
 assert.equal(useHordeDraw({...base,horde:false}),false);
 // A blocked Horde must not be preferred even without HF; the separate
 // guarded alternative lane can still review and use other free engines.
 assert.equal(useHordeDraw({...base,hf:false}),false);
 assert.equal(useHordeDraw({...base,hf:false,now:t0+60000}),true);
});

test("provider Retry-After accepts seconds and HTTP dates",async()=>{
 const {retryDelay,askHorde}=await import("../src/horde-draw.mjs");
 assert.equal(retryDelay("120",t0),120000);
 assert.equal(retryDelay(new Date(t0+180000).toUTCString(),t0),180000);
 assert.equal(retryDelay("invalid",t0),0);
 assert.equal(retryDelay(new Date(t0-1000).toUTCString(),t0),0);
 assert.equal(retryDelay(null,t0),0);
 let calls=0;
 await assert.rejects(askHorde("original cartoon landscape",{seed:1,fetcher:async()=>{calls++;return new Response(JSON.stringify({rc:"RateLimited"}),{status:429,headers:{"Retry-After":"120"}})}}),e=>e.message==="horde_429"&&e.rest===120000);
 assert.equal(calls,1);
});

test("one usable HF run produces a scene, preserving the last free run",async()=>{
 const s=studio();await s.ready();s.trained();const picture=new Uint8Array(6000);picture.set([0xff,0xd8,0xff,0xe0]);const calls=[];
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"false",HF_TOKEN:"hf_secret",VIDEO:{}};
 const fetcher=async(url,init)=>{
  if(url.endsWith("/zero-gpu/quota"))return Response.json({current:137,base:300,runs:{remaining:2,limit:8}});
  if(url.endsWith("/call/infer")){calls.push(JSON.parse(init.body).data);return Response.json({event_id:"0123456789"})}
  if(url.includes("/call/infer/"))return new Response('event: complete\ndata: [{"path":"/tmp/out.jpg"},1]\n\n');
  if(url.includes("/file="))return new Response(picture);
  return Response.json({choices:[{message:{content:JSON.stringify({voto:9,difetti:[],scritte:false,corpo:false,coerenza:true,composizione:true})}}]});
 };
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});
 assert.equal(calls.length,1);assert.equal(calls[0][6],1024,"scene height instead of portrait");
 const row=s.db.sql.prepare("SELECT body FROM studio_episodes").get(),body=JSON.parse(row.body);
 assert.ok(body.disegni.s01?.approved||body.disegni.s01?.look,"the available GPU turn creates a production scene");
});

test("a verified background engine works independently of Horde, HF and PixelSter",async()=>{
 const s=studio();await s.ready();s.trained();
 const {runStudioMediaDiagnostic}=await import("../src/studio-media-providers.mjs");
 const {scoutProviders}=await import("../manager/scout-providers.mjs");
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"false",AION_PIXELSTER_ENABLED:"false",AION_SCOUT_KEYS:JSON.stringify({freeai:{key:"fake",freeOnly:true}})};
 s.db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider='freeai'").run();
 s.db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES('freeai',?,'verified',?,?)").run(new Date(t0).toISOString().slice(0,10),new Date(t0).toISOString(),scoutProviders.freeai.model);
 const png="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAIAAAAlC+aJAAAAb0lEQVR4nO3PAQkAAAyEwO9feoshgnABdLep8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3IPanc8OLDQitxAAAAAElFTkSuQmCC";
 let calls=0;
 const fetcher=async url=>{assert.equal(url,"https://api.free.ai/v1/image/generate/");calls++;return Response.json({image_url:png})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:s.time})).state,"verified");
 s.later(60000);
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[3]]}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});
 const saved=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);
 assert.equal(saved.disegni.s01.source,"Free.ai SDXL");assert.equal(saved.disegni.s01.look,true);assert.equal(calls,2);
});
test("studio snapshot exposes only active media-provider cooldowns",async()=>{
 const s=studio();await s.ready();
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("horde",t0+120000);
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("hf_draw",t0-1);
 const snapshot=await studioSnapshot(s.db,t0,s.env);
 assert.deepEqual(snapshot.media_cooldowns,{horde:t0+120000});
});

test("oversized storyboard reviews cover every scene, independent authors and global continuity",async()=>{
 const input={copione:{battute},luogo:"mercato"},previous={value:good.disegnatore,engine:"writer",engines:["writer","coauthor"],mark:null,hard:[],defects:[]};
 let rejected=false,overview=0;const covered=[];
 const desk={room:()=>true,elapsed:()=>0,sizeRejected:()=>rejected,ask:async(role,system,data,parse,opts)=>{
  assert.equal(role,"controllore");assert.deepEqual(opts.avoid,previous.engines);rejected=false;
  if(data.lavoro){rejected=true;return null}
  if(data.sequenza){overview++;assert.equal(data.sequenza.length,30);return {engine:"global",value:{mark:8,defects:[]}}}
  const numbers=data.materiale.righe.map(r=>r.riga);covered.push(...numbers);
  assert.equal(data.materiale.scene.length,numbers.length);
  return {engine:"critic",value:{mark:numbers.includes(11)?7.5:9,defects:numbers.includes(11)?["Scena 11: correggere la luce"]:[]}};
 }};
 const result=await make(desk,{},"disegnatore",input,{previous,rounds:1});
 assert.deepEqual(covered,Array.from({length:30},(_,i)=>i+1));assert.equal(overview,1);
 assert.equal(result.best.mark,7.5);assert.deepEqual(result.best.critics,["critic","global"]);
});
test("partial storyboard reviews are resumed without repeating approved segments or accepting the draft early",async()=>{
 const input={copione:{battute},luogo:"mercato"},previous={value:good.disegnatore,engine:"writer",engines:["writer","coauthor"],mark:null,hard:[],defects:[]};
 let rejected=false,stop=true;const covered=[];
 const desk={room:()=>true,elapsed:()=>0,sizeRejected:()=>rejected,ask:async(role,sys,data,parse,opts)=>{
  assert.equal(role,"controllore");assert.deepEqual(opts.avoid,previous.engines);rejected=false;
  if(data.lavoro){rejected=true;return null}
  if(data.sequenza)return {engine:"critic",value:{mark:9,defects:[]}};
  const n=data.materiale.righe[0].riga;if(stop&&n>10)return null;
  covered.push(n);return {engine:"critic",value:{mark:9,defects:[]}};
 }};
 const first=await make(desk,{},"disegnatore",input,{previous,rounds:1});
 assert.equal(first.best.mark,null);assert.equal(first.best.reviewParts.length,2);
 stop=false;
 const second=await make(desk,{},"disegnatore",input,{previous:first.best,rounds:1});
 assert.deepEqual(covered,[1,6,11,16,21,26]);assert.equal(second.best.mark,9);
});

test("a configured but unusable alternative cannot starve native drawing during Horde cooldown",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AION_HORDE_ENABLED:"true",AION_SCOUT_KEYS:JSON.stringify({freeai:{key:"fake",freeOnly:true}})};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]},draw_router:{native_quality_fallback:true}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("horde",t0+600000);
 let calls=0;
 for(let i=0;i<4;i++){
  await studioTick(env,{fetcher:async()=>{calls++;throw Error("unexpected request")},clock:s.time,now:s.time(),idle:false});
  s.later(60000);
 }
 assert.equal(calls,0);
 assert.equal(JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body).disegni.s01.approved,true);
});

test("profession rounds restart independently on the next actual dispatch",async()=>{
 const {recordAttempt}=await import("../src/studio.mjs");
 const team=["a","b"],writer={},reviewer={};
 recordAttempt(writer,team,"a",true,1);
 recordAttempt(reviewer,team,"a",false,2);
 recordAttempt(writer,team,"a",true,3);
 assert.equal(writer.number,1);
 recordAttempt(writer,team,"b",false,4);
 recordAttempt(writer,team,"b",true,5);
 assert.equal(writer.number,2);
 assert.equal(writer.previous.results.b.ok,false);
 assert.equal(writer.results.a,undefined);
 assert.equal(reviewer.results.a.ok,false);
});
test("the dashboard reads real role outcomes across ticks",async()=>{
 const s=studio();await s.ready();s.trained();
 s.begin();await s.tick();
 const snapshot=await studioSnapshot(s.db,s.time(),s.env);
 assert.ok(Object.values(snapshot.city.ricercatore.results).some(x=>x.ok));
 assert.equal(snapshot.city.images.results,undefined);
});

test("one image timeout puts native drawing behind Horde without assigning the scene to a text engine",async()=>{
 const s=studio({ai:{draw(){throw Error("timeout")}}});await s.ready();s.trained();
 const env={...s.env,AION_HORDE_ENABLED:"true"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 const urls=[];
 const fetcher=async url=>{urls.push(url);return Response.json({id:crypto.randomUUID()},{status:202})};
 for(let i=0;i<2;i++){
  await studioTick(env,{fetcher,clock:s.time,now:s.time(),idle:false});
  s.later(60000);
 }
 const {city}=await studioSnapshot(s.db,s.time(),env);
 assert.equal(city.images.results.Cloudflare.ok,false);
 assert.equal(city.images.team.at(-1),"Cloudflare");
 assert.equal(city.images.team.includes("groq"),false);
 assert.equal(urls.length,1);
 assert.match(urls[0],/generate\/async/);
});

test("a saved image gets visual review during generator cooldown and names a failing reviewer",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AI:undefined,HF_TOKEN:"fake"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]},disegni:{s01:{look:true,tries:0}}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("hf_draw",t0+600000);
 const image="UklGR"+"RAAA".repeat(750);
 await s.db.batch(writeMedia(s.db,1,"s01",image));
 const calls=[];
 await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher:async url=>{calls.push(url);return new Response("",{status:503})}});
 assert.equal(calls.length,1);assert.match(calls[0],/requesty/);
 const row=s.db.sql.prepare("SELECT error,body FROM studio_episodes").get();
 assert.match(row.error,/Visione requesty.*503/);
 assert.equal(JSON.parse(row.body).disegni.s01.look,true);
 assert.equal(await readMedia(s.db,1,"s01"),image);
 const {city}=await studioSnapshot(s.db,s.time(),env);
 assert.equal(city.vision.results.requesty.ok,false);
 assert.equal(city.images.results,undefined);
});

test("one primary profession per model, constrained by compatibility and measured quality",async()=>{
 const {tradePlan}=await import("../src/studio.mjs");
 const teams={ricercatore:["a","b"],montatore:["a","c"]};
 const roles={ricercatore:{engines:{a:[3,3,3]}},montatore:{engines:{a:[9,9,9]}}};
 const {primary}=tradePlan(teams,roles,{});
 assert.deepEqual(primary,{a:"montatore",b:"ricercatore",c:"montatore"});
});
test("token efficiency is compared within role and missing measurements remain neutral",async()=>{
 const {tradePlan}=await import("../src/studio.mjs");
 const base={calls:4,success:4,measured:4,valid:4};
 const {factors:{analista:f}}=tradePlan({analista:["short","long","unknown"]},{},{analista:{usage:{short:{...base,tokens:2400},long:{...base,tokens:9000}}}});
 assert.ok(f.short>f.long);assert.equal(f.unknown,1);
});
test("unused reserves cannot hold an assigned team in a completed round",async()=>{
 const {recordAttempt}=await import("../src/studio.mjs");
 const round={};
 for(let i=1;i<=2;i++)recordAttempt(round,["a","b"],"a",true,i,["a"]);
 assert.equal(round.number,2);
});

test("unverified image alternatives skip a 30-scene scan and preserve checkpoints",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"true",AION_PIXELSTER_ENABLED:"true"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore,disegni:{s01:{approved:true,done:true}}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("horde",t0+600000);
 const result=await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher:async()=>assert.fail("no dispatch")});
 assert.equal(result.noDispatch,true);
 const row=s.db.sql.prepare("SELECT body,tries,next_at FROM studio_episodes").get();
 assert.deepEqual(JSON.parse(row.body).disegni,b.disegni);
 assert.equal(row.tries,0);assert.equal(row.next_at,t0+60000);
});

test("compact audio keeps every line, expands triples and requires independent review",async()=>{
 const input={copione:good.sceneggiatore},calls=[];
 const desk={elapsed:()=>0,room:()=>true,ask:async(id,text,data,parse)=>{
  calls.push(id);
  if(id==="controllore"){
   assert.deepEqual(data.lavoro.righe,good.voce.righe);
   return {engine:"other",value:{mark:9,defects:[]}};
  }
  assert.match(text,/terna/);
  const tuples=good.voce.righe.map(r=>[r.ritmo,r.pausa,r.suono]);
  const raw=righe=>JSON.stringify({musica:good.voce.musica,righe});
  assert.throws(()=>parse(raw([[1,0.2]])),/invalid_response/);
  assert.throws(()=>parse(raw([[1,0.2,"wrong"]])),/invalid_response/);
  return {engine:"author",value:parse(raw(tuples))};
 }};
 const {best}=await make(desk,{},"voce",input,{rounds:1});
 assert.deepEqual(calls,["voce","controllore"]);assert.equal(best.mark,9);
});
test("local audio rule failures do not spend a reviewer request",async()=>{
 const calls=[],desk={elapsed:()=>0,room:()=>true,ask:async(id)=>{
  calls.push(id);return {engine:"author",value:{...good.voce,righe:good.voce.righe.slice(0,5)}};
 }};
 const {best}=await make(desk,{},"voce",{copione:good.sceneggiatore},{rounds:1});
 assert.deepEqual(calls,["voce"]);assert.ok(best.hard.length);assert.equal(best.mark,null);
});
test("image retry prioritizes specific defects; snapshot distinguishes rejected from pending and approved",async()=>{
 const {correctedPrompt}=await import("../src/studio.mjs");
 const prompt=correctedPrompt("a scene",{defects:["Match the exact character count","wrong arm","wrong arm"]});
 assert.equal(prompt,"Avoid these mistakes: wrong arm. a scene");
 const s=studio();await s.ready();s.trained();
 const disegni={s01:{mark:3,approved:false},s02:{look:true},s03:{approved:true},s04:{job:"secret-job"}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({disegni}),t0,t0);
 const snapshot=await studioSnapshot(s.db,t0,s.env);
 assert.deepEqual(snapshot.episodes[0].scene_status,{s01:"rejected",s02:"review",s03:"approved",s04:"queued"});
});

test("three malformed role outputs rest only that trade while normal outages still count",async()=>{
 const {formatOutcome}=await import("../src/studio.mjs");
 const {usageChanges}=await import("../manager/accounting.mjs");
 const s=studio();await s.ready();
 const audio={},board={};
 for(let i=0;i<3;i++){
  formatOutcome(audio,"kilo",false,t0+i);
  await s.db.batch(usageChanges(s.db,"kilo",{failed:1,fault:"studio_role_format"}));
 }
 assert.equal(audio.formats.kilo.until,t0+2+300000);
 assert.equal(board.formats,undefined);
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM ai_engine_streaks WHERE provider='kilo'").get().n,0);
 await s.db.batch(usageChanges(s.db,"kilo",{failed:1,fault:"timeout"}));
 assert.equal(s.db.sql.prepare("SELECT failures FROM ai_engine_streaks WHERE provider='kilo'").get().failures,1);
 formatOutcome(audio,"kilo",true,t0+300003);
 assert.equal(audio.formats.kilo,undefined);
});

test("a rejected author yields the next draft to another eligible writer",async()=>{
 const s=studio({mark:()=>6});await s.ready();s.trained();s.begin();
 const writers=[];
 await s.tick({fetcher:async(url,init)=>{
  const sys=JSON.parse(init?.body??"{}").messages?.[0]?.content??"";
  if(sys.includes("Sei Ricercatore"))writers.push(new URL(url).hostname);
  return s.fetcher(url,init);
 }});
 assert.ok(writers.length>=2,JSON.stringify(writers));
 assert.notEqual(writers[0],writers[1]);
});

test("HF drawing fails closed when quota is unreadable, with a minute recovery clock",async()=>{
 const s=studio();await s.ready();s.trained();const env={...s.env,AI:undefined,HF_TOKEN:"fake"},calls=[];
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 const r=await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher:async url=>{calls.push(url);assert.match(url,/zero-gpu\/quota/);return new Response("",{status:503})}});
 assert.match(r.error,/quota_wait/);assert.equal(calls.length,1);assert.equal(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='hf_draw'").get().until_at,t0+60000);
});

test("Horde IP cooldown parks outstanding jobs and lets native drawing complete the same scene",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AION_HORDE_ENABLED:"true"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:good.disegnatore.scene.slice(0,2).map(x=>({...x,chi:[]}))},disegni:{
  s01:{tries:0,mark:null,job:"00000000-0000-0000-0000-000000000001"},s02:{tries:1,mark:9,done:true,approved:true}
 },draw_router:{circular:{last:"AI Horde",failed:true,nextAt:t0},horde_blocked_until:t0+3600000}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 s.db.sql.prepare("INSERT INTO studio_provider_cooldowns VALUES(?,?)").run("horde",t0+3600000);
 let result;for(let i=0;i<4;i++){result=await studioTick(env,{clock:s.time,now:s.time(),idle:false,fetcher:async url=>assert.fail("Unexpected external dispatch "+url)});if(result.moved==="render")break;s.later(60000)}
 const row=s.db.sql.prepare("SELECT stage,body FROM studio_episodes").get(),saved=JSON.parse(row.body);
 assert.equal(row.stage,"render",JSON.stringify(result));assert.equal(saved.disegni.s01.approved,true);
 assert.equal(saved.disegni.s01.parked_horde_job,b.disegni.s01.job);assert.equal(saved.disegni.s01.job,undefined);
 assert.deepEqual(saved.disegni.s02,b.disegni.s02);
 assert.equal(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='horde'").get().until_at,t0+3600000);
});

test("short Horde abuse timeout protects only Horde and admits alternative diagnostics before the next attempt",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,AI:undefined,AION_HORDE_ENABLED:"true",AION_PIXELSTER_ENABLED:"true"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 let horde=0,pixel=0;
 const fetcher=async url=>{
  if(url.includes("aihorde.net")){horde++;return Response.json({rc:"TimeoutIP",message:"Due to abuse prevention, your IP address has been put into timeout."},{status:403,headers:{"Retry-After":"60"}})}
  if(url.includes("freeapi.pro")){pixel++;return new Response("",{status:503})}
  throw Error("unexpected "+url);
 };
 await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher});
 assert.equal(horde,1);
 assert.equal(s.db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='horde'").get().until_at,t0+900000);
 s.later(60000);await studioTick(env,{clock:s.time,now:s.time(),idle:false,fetcher});
 assert.equal(horde,1);assert.equal(pixel,1);
});
test("visual specialists are not removed by textual primary assignments and understaffed text trades get compatible coverage",async()=>{
 const s=studio();await s.ready();s.trained();
 const {city}=await studioSnapshot(s.db,s.time(),s.env);
 assert.ok(city.vision.team.includes("requesty"));assert.ok(city.vision.specialists.includes("requesty"));
 const {tradePlan}=await import("../src/studio.mjs");
 const {primary}=tradePlan({ricercatore:["a","b"],montatore:["a","b"]},{ricercatore:{engines:{a:[10,10],b:[10,10]}},montatore:{engines:{a:[1,1],b:[1,1]}}},{});
 assert.equal(Object.values(primary).filter(x=>x==="montatore").length,1);
});

test("Cloudflare independently reviews a saved external image within the existing shared image budget",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,REQUESTY_API_KEY:undefined,AION_HORDE_ENABLED:"false"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]},disegni:{s01:{look:true,tries:0,source:"PixelSter"}}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 const image="UklGR"+"RAAA".repeat(750);await s.db.batch(writeMedia(s.db,1,"s01",image));
 await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher:async()=>assert.fail("no external review")});
 const row=s.db.sql.prepare("SELECT stage,body FROM studio_episodes").get(),saved=JSON.parse(row.body);
 assert.equal(row.stage,"render");assert.equal(saved.disegni.s01.by,"cloudflare");assert.equal(saved.disegni.s01.approved,true);
 assert.equal(s.db.sql.prepare("SELECT used FROM studio_neuron_reservations").get().used,110);
 assert.equal(s.db.sql.prepare("SELECT neurons FROM studio_days").get().neurons,110);
 assert.equal((await studioSnapshot(s.db,s.time(),env)).city.vision.results.cloudflare.ok,true);
});
test("Cloudflare image reviewer does not run once the Studio neuron share is reserved",async()=>{
 const s=studio();await s.ready();s.trained();
 const env={...s.env,REQUESTY_API_KEY:undefined,AION_HORDE_ENABLED:"false"};
 const b={idea:good.ricercatore,copione:good.sceneggiatore,tavole:{scene:[good.disegnatore.scene[0]]},disegni:{s01:{look:true,tries:0,source:"PixelSter"}}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(b),t0,t0);
 const image="UklGR"+"RAAA".repeat(750);await s.db.batch(writeMedia(s.db,1,"s01",image));
 s.db.sql.prepare("INSERT INTO studio_days VALUES('2026-12-26',?,0)").run(DAILY_NEURONS);
 await studioTick(env,{clock:s.time,now:t0,idle:false,fetcher:async()=>assert.fail("no external review")});
 assert.equal(s.calls.length,0);assert.equal(JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body).disegni.s01.look,true);
});

test("short creative bundle commits script and storyboard together with independent QA",async()=>{
 const s=studio();await s.ready();s.trained();await setStudioControl(s.db,"production",s.time());
 const body={production_profile:"short-vertical-v1",idea:good.ricercatore};
 const bundle={copione:{titolo:"Il guanto",riassunto:"Nina salva il guanto.",battute:Array.from({length:5},(_,i)=>({chi:"",testo:"",azione:"Nina corre sulla passerella "+(i+1),durata:3}))},tavole:{scene:good.disegnatore.scene.slice(0,5)}};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify(body),s.time(),s.time());
 let writes=0,checks=0,writers=[],reviewers=[];
 const fetcher=async(url,init)=>{
  const sys=JSON.parse(init.body).messages[0].content;
  if(sys.includes("Valuta il lavoro")){checks++;reviewers.push(url);return Response.json({choices:[{message:{content:JSON.stringify({voto:9,difetti:[]})}}]});}
  assert.ok(sys.includes("Produci insieme il copione"));writes++;writers.push(url);
  return Response.json({choices:[{message:{content:JSON.stringify(bundle)}}]});
 };
 const r=await s.tick({fetcher,idle:false});
 assert.equal(r.moved,"sound");
 const row=s.db.sql.prepare("SELECT stage,body,title FROM studio_episodes").get(),b=JSON.parse(row.body);
 assert.equal(row.stage,"sound");assert.equal(row.title,"Il guanto");assert.equal(b.creative_bundle,true);
 assert.equal(b.copione.battute.length,5);assert.equal(b.tavole.scene.length,5);
 assert.equal(b.controlli.script.combined,true);assert.equal(b.controlli.board.combined,true);
 assert.notEqual(b.controlli.script.scritto_da,b.controlli.script.controllato_da);
 assert.equal(writes,1);assert.equal(checks,1);assert.notEqual(writers[0],reviewers[0]);
});

test("failed bundle keeps the same project and falls back without passing invalid storyboard",async()=>{
 const s=studio();await s.ready();s.trained();await setStudioControl(s.db,"production",s.time());
 const body={production_profile:"short-vertical-v1",idea:good.ricercatore};
 const copione={titolo:"Il guanto",riassunto:"Nina salva il guanto.",battute:Array.from({length:5},(_,i)=>({chi:"",testo:"",azione:"Nina corre sulla passerella "+(i+1),durata:3}))};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify(body),s.time(),s.time());
 let plain=false;
 const fetcher=async(url,init)=>{
  const sys=JSON.parse(init.body).messages[0].content;
  if(sys.includes("Valuta il lavoro"))return Response.json({choices:[{message:{content:'{"voto":9,"difetti":[]}'}}]});
  const result=sys.includes("Produci insieme il copione")?{copione,tavole:{scene:good.disegnatore.scene.slice(0,1)}}:copione;
  if(result===copione)plain=true;
  return Response.json({choices:[{message:{content:JSON.stringify(result)}}]});
 };
 await s.tick({fetcher,idle:false});
 let row=s.db.sql.prepare("SELECT id,stage,body FROM studio_episodes").get(),b=JSON.parse(row.body);
 assert.equal(row.stage,"script");assert.equal(b.creative_split,true);assert.equal(b.copione,undefined);assert.equal(b.tavole,undefined);
 s.later(60000);
 await s.tick({fetcher,idle:false});
 row=s.db.sql.prepare("SELECT id,stage,body FROM studio_episodes").get();b=JSON.parse(row.body);
 assert.equal(row.id,1);assert.equal(row.stage,"board");assert.equal(b.copione.titolo,"Il guanto");assert.equal(b.tavole,undefined);assert.equal(plain,true);
});
