import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {ensureAccounting} from "../manager/accounting.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {ROLES,PLAN,fill,seriesOf,checkerTask,analystTask,drawingPrompt} from "../src/studio-roles.mjs";
import {studioTick,studioSnapshot,nextTraining,pick,readMedia,writeMedia,materials,STUDIO_SCHEMA,STAGES,EVERY,DAILY_NEURONS,IMAGE_MODEL} from "../src/studio.mjs";
import {fromWorkshop,runnerRequest,finalCheck} from "../src/studio-runner.mjs";
import {onRequestGet,onRequestPost} from "../functions/api/studio.js";
const t0=Date.parse("2026-12-26T10:02:00Z");
const battute=Array.from({length:14},(_,i)=>({chi:["Nina","Lumo","Ospite"][i%3],testo:"Questa è la battuta numero "+(i+1)+" e parla piano sotto la pioggia di sera"}));
const good={
 ricercatore:{titolo:"Il guanto spaiato",ospite:{nome:"Rita",aspetto:"a tall woman in her fifties with silver hair and a green raincoat",voce:"f"},perduto:"un guanto rosso",luogo:"il mercato sull'acqua",colpo:"il guanto era di Nina",gancio:"Cercava un guanto, uno solo."},
 sceneggiatore:{titolo:"Il guanto spaiato",battute},
 disegnatore:{scene:battute.map((_,i)=>({inquadratura:["wide shot","close-up","low angle"][i%3],chi:i%2?["Nina","Lumo"]:["Ospite"],disegno:"She walks slowly along the wet market pier while lantern light trembles on dark water behind her "+i}))},
 voce:{musica:{atmosfera:"tenera",tempo:72},righe:battute.map((_,i)=>({ritmo:i%2?1:.95,pausa:.2+i%4/5,suono:i%4?"none":"rain"}))},
 montatore:{scene:battute.map((_,i)=>({movimento:["zoom_in","pan_left","zoom_out","tilt_up"][i%4],effetto:"rain",forza:.08}))},
 pubblicatore:{titolo:"Il guanto che nessuno reclama",descrizione:"Una donna sale sul tram di mezzanotte con una mano nuda. Nina sa bene dove portarla, e forse sa anche il perché. Immagini e voci create con l'IA.",didascalia:"Un guanto, un tram, una domanda.",hashtag:["#anime","#storiebrevi","#tram","#cortometraggio"]}
};
const plan=n=>({titolo:"L'ultimo minuto",mondo:"Una città dove ogni orologio decide l'ora del suo quartiere",protagonisti:[{nome:"Mira",carattere:"testarda",aspetto:"a 17 year old girl with a long black braid and a yellow work apron",voce:"f"},{nome:"Tic",carattere:"timido",aspetto:"a small brass owl robot with round green eyes and tiny wings",voce:"m"}],colori:"teal and gold",filo:"Mira cerca il minuto rubato a suo padre",episodi:Array.from({length:n},(_,i)=>"Mira ripara l'orologio numero "+(i+1)+" e scopre un pezzo della verità")});
// The engines answer by the trade they are asked for; every call moves the clock forward.
function studio({mark=()=>9,ai=null}={}){
 const db=database();let clock=t0;const calls=[];
 const env={DB:db,AION_STUDIO:"true",AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_EDGE_ZERO_SPEND:"confirmed",AION_EDGE_MODEL:"@cf/google/gemma-4-26b-a4b-it",
  GROQ_API_KEY:"k",AION_GROQ_FREE_VERIFIED:"true",SEALION_API_KEY:"k",AION_SEALION_FREE_VERIFIED:"true",AION_SEALION_MODEL:"s",INFERAFT_API_KEY:"k",AION_INFERAFT_FREE_VERIFIED:"true",AION_INFERAFT_MODEL:"i",
  AI:{run:async(model,x)=>{calls.push(model);if(model===IMAGE_MODEL)return ai?.draw?ai.draw(x):{image:"iVBO"+"RAAA".repeat(750)};return {response:JSON.stringify(ai?.look?.()??{voto:9,difetti:[],scritte:false,corpo:false}),usage:{neurons:12}}}}};
 const fetcher=async(url,init)=>{
  clock+=13000;const q=JSON.parse(init?.body??"{}"),sys=q.messages?.[0].content??"",data=q.messages?JSON.parse(q.messages[1].content):null;let a;calls.push(new URL(url).hostname);
  if(/Due versioni/.test(sys))a={A:6,B:8};else if(/Valuta il lavoro/.test(sys))a={voto:mark(calls.length),difetti:["Più concreto."]};else if(/Chiave: lezione/.test(sys))a={lezione:"Mostra un gesto preciso invece di spiegare l'emozione."};
  else if(data?.battute?.[0]?.riga)a={difetti:[{riga:2,motivo:"x"}]};else if(data?.video)a={piu_guardato:"A",piu_iscritti:"B",meno_guardato:"C"};
  else if(sys.includes(PLAN.ask))a=plan(data.episodi);else a=good[Object.keys(ROLES).find(id=>sys.includes(fill(ROLES[id].ask,data)))];
  if(data?.nomi&&a?.battute)a={...a,riassunto:"Mira trova una lancetta.",battute:a.battute.map(b=>({...b,chi:{Nina:"Mira",Lumo:"Tic"}[b.chi]??b.chi}))};
  if(data?.nomi&&a?.scene?.[0]?.chi)a={scene:a.scene.map(x=>({...x,chi:x.chi.map(c=>({Nina:"Mira",Lumo:"Tic"})[c]??c)}))};
  return Response.json({choices:[{message:{content:JSON.stringify(a)}}],usage:{total_tokens:900}});
 };
 const ready=async()=>{await ensureInfrastructure(db);await ensureAccounting(db);await syncIntegrationKnowledge(db);await syncContracts(db);db.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('groq','sealion','inferaft')");for(const s of STUDIO_SCHEMA)await db.prepare(s).run()};
 const trained=()=>{for(const id of Object.keys(ROLES))db.sql.prepare("INSERT INTO studio_roles VALUES(?,2,1,'[]','{}',?)").run(id,t0)};
 return {db,env,calls,fetcher,ready,trained,tick:(x={})=>studioTick(env,{fetcher,clock:()=>clock,now:clock,...x}),later:ms=>{clock+=ms},time:()=>clock};
}
test("every role accepts good work and names what is wrong",()=>{
 const x={copione:{battute},scene:battute,episodi_precedenti:[]};
 for(const [id,r] of Object.entries(ROLES))if(!r.exam)assert.deepEqual(r.check(r.parse(JSON.stringify(good[id]),x),x),[],id);
 assert.throws(()=>ROLES.sceneggiatore.parse("no",x),/invalid_response/);
 assert.match(ROLES.sceneggiatore.check({titolo:"x",battute:[...battute.slice(1),{chi:"Nina",testo:"Sembri Naruto"}]}).join(" "),/altri/);
 assert.match(ROLES.disegnatore.check({scene:good.disegnatore.scene.slice(1)},x).join(" "),/ne servono 14/);
 assert.match(ROLES.pubblicatore.check({...good.pubblicatore,descrizione:"x".repeat(200)}).join(" "),/uso dell'IA/);
 assert.match(ROLES.ricercatore.check(good.ricercatore,{episodi_precedenti:[{titolo:"altro",perduto:"Un guanto rosso"}]}).join(" "),/Ripete/);
});
test("exercises with a known answer are marked by code",()=>{
 for(let s=0;s<40;s++){
  const c=checkerTask(s);assert.ok(c.answer.length>=2);assert.equal(new Set(c.answer.map(a=>a.riga)).size,c.answer.length);
  assert.equal(ROLES.controllore.mark({difetti:c.answer},c.answer),10);assert.equal(ROLES.controllore.mark({difetti:[]},c.answer),0);
  const a=analystTask(s);assert.equal(ROLES.analista.mark(a.answer,a.answer),10);
 }
});
test("everybody practises, studies and practises again before the first episode",()=>{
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
test("the best draft respects the rules first",()=>{
 const d=(mark,hard=[])=>({mark,hard});assert.equal(pick([d(9,["x"]),d(6),d(7)]).mark,7);assert.equal(pick([d(9,["x"]),d(null)]).mark,null);assert.equal(pick([]),null);
});
test("an episode goes through every stage and waits for its editing",async()=>{
 const s=studio();await s.ready();s.trained();
 assert.equal((await s.tick()).did,"started");
 const seen=[];for(let i=0;i<20;i++){const r=await s.tick();if(r.did!=="episode")break;seen.push(r.stage);s.later(60000)}
 assert.deepEqual([...new Set(seen)],STAGES.slice(0,7));
 const e=s.db.sql.prepare("SELECT * FROM studio_episodes").get(),b=JSON.parse(e.body);assert.equal(e.stage,"render");assert.equal(e.title,"Il guanto spaiato");assert.equal(Object.keys(b.disegni).length,14);
 for(const c of Object.values(b.controlli))assert.notEqual(c.scritto_da,c.controllato_da);
 assert.ok(await readMedia(s.db,e.id,"s14"));assert.ok(await readMedia(s.db,0,"ref-Nina"),"the cast is kept for the next episodes");
 assert.equal((await s.tick({idle:false})).did,"nothing","it waits for the workshop");
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");assert.equal((await s.tick({idle:false})).did,"nothing");
 s.later(EVERY);assert.equal((await s.tick({idle:false})).did,"started","one every three days");
});
test("bad work does not pass, and a drawing with letters in it is made again",async()=>{
 const s=studio({mark:()=>4});await s.ready();s.trained();await s.tick();const r=await s.tick();assert.equal(r.moved,null);assert.match(r.error,/sotto il minimo/);
 let n=0;const p=studio({ai:{look:()=>n++===0?{voto:10,difetti:["sign"],scritte:true,corpo:false}:{voto:9,difetti:[],scritte:false,corpo:false}}});await p.ready();p.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};p.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);

 for(let i=0;i<8;i++)await p.tick();const d=JSON.parse(p.db.sql.prepare("SELECT body FROM studio_episodes").get().body).disegni;assert.equal(d.s01.tries,2);assert.equal(d.s02.tries,1);
});
test("drawings stop at the free daily share",async()=>{
 const s=studio();await s.ready();s.trained();s.db.sql.prepare("INSERT INTO studio_days VALUES('2026-12-26',?,0)").run(DAILY_NEURONS-50);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify({idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore}),t0,t0);
 const r=await s.tick();assert.equal(r.error,"daily_images_used");assert.ok(!s.calls.includes(IMAGE_MODEL));assert.ok(s.db.sql.prepare("SELECT next_at FROM studio_episodes").get().next_at>Date.parse("2026-12-27T00:00:00Z"));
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
 assert.equal(materials("edit",{copione:{battute},tavole:good.disegnatore}).scene.length,14);
});
const PASS="a1".repeat(32),HASH=createHash("sha256").update(PASS).digest("hex");
const givePass=(s,until=t0+3600000)=>s.db.sql.prepare("INSERT OR REPLACE INTO studio_pass VALUES(?,?)").run(HASH,until);
const ask=(pass,body={})=>new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+pass},body:JSON.stringify(body)});
test("only a pass that is known and still valid opens the workshop door",async()=>{
 const s=studio();await s.ready();const open=pass=>fromWorkshop(ask(pass),s.db,t0);
 assert.equal(await open(PASS),false);givePass(s);assert.equal(await open(PASS),true);assert.equal(await open(HASH),false,"the stored hash is no pass");assert.equal(await open("b2".repeat(32)),false);
 givePass(s,t0);assert.equal(await open(PASS),false,"ended");givePass(s,t0+7*3600000);assert.equal(await open(PASS),false,"too long");
});
test("the workshop gets its job, sends the preview and the finished video is checked",async()=>{
 const s=studio();await s.ready();givePass(s);const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore,suono:good.voce,montaggio:good.montatore,uscita:good.pubblicatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,title,body,created_at,updated_at) VALUES('render','T',?,?,?)").run(JSON.stringify(body),t0,t0);await s.db.batch(writeMedia(s.db,1,"s01","B".repeat(2000000)));
 const call=async x=>(await runnerRequest({env:s.env,request:ask(PASS,x)},{now:t0})).json();
 assert.equal((await call({action:"job"})).job.lines.length,14);assert.equal((await call({action:"picture",episode:1,name:"s01"})).data.length,2000000);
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
test("the variables fit the free plan: 64 with those set by hand and the secrets",async()=>{
 // keep_vars keeps every variable already online, so one taken out of the file still counts.
 const online=13,secrets=7,text=(await readFile(new URL("../wrangler.jsonc",import.meta.url),"utf8")).replace(/^\s*\/\/.*$/gm,"");
 const vars=Object.keys(JSON.parse(text).vars);assert.ok(vars.length+online+secrets<=64,vars.length+" in the file: Cloudflare refuses the deployment");
});
test("translated keys and the guest's own name are understood",()=>{
 const s=ROLES.sceneggiatore.parse(JSON.stringify({title:"T",lines:Array.from({length:6},()=>({who:"Elio",text:"Una frase."}))}),{idea:{ospite:{nome:"Elio"}}});
 assert.equal(s.battute[0].chi,"Ospite");assert.equal(s.titolo,"T");assert.throws(()=>ROLES.sceneggiatore.parse("null",{}));
});
const post=(s,body,key="v")=>onRequestPost({env:{...s.env,AION_VIEW_TOKEN:"v"},request:new Request("https://x/api/studio",{method:"POST",headers:{Authorization:"Bearer "+key},body:JSON.stringify(body)})});
const idea={idea:"Una ragazza ripara orologi che tornano indietro di un minuto",kind:"season",episodes:3};
test("only Mirko's access can leave an idea, and a wrong one is refused",async()=>{
 const s=studio();assert.equal((await post(s,idea,"no")).status,401);
 for(const x of [{...idea,idea:"corta"},{...idea,kind:"film"},{...idea,episodes:40},{...idea,episodes:"3"},null])assert.equal((await post(s,x)).status,400);
 for(let i=0;i<10;i++)assert.equal((await post(s,idea)).status,200);assert.equal((await post(s,idea)).status,409,"at most ten in line");
 assert.equal((await post(s,{stop:"1 OR 1"})).status,400);assert.equal((await post(s,{stop:1})).status,200);assert.equal((await post(s,idea)).status,200);
});
test("an idea gets its plan at once, then a season remembers what it told and goes before the other episodes",async()=>{
 const s=studio();await s.ready();
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('script',?,?,?)").run(JSON.stringify({idea:good.ricercatore}),t0,t0);
 await post(s,idea);const p=await s.tick();assert.equal(p.did,"plan");assert.equal(p.moved,"active");
 assert.equal((await s.tick()).did,"training","the episodes wait for the basic training");
 s.db.sql.exec("DELETE FROM studio_roles");s.trained();
 assert.deepEqual(await s.tick(),{did:"started",episode:2,story:1});
 for(let i=0;i<20;i++){const r=await s.tick({idle:false});if(r.moved==="render")break;assert.equal(r.episode,2,"Mirko's story first");s.later(60000)}
 const b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes WHERE id=2").get().body);assert.equal(b.copione.battute[0].chi,"Mira");assert.ok(await readMedia(s.db,-1,"ref-2"),"the cast of the story is kept");
 assert.equal((await s.tick({idle:false})).episode,1,"the other episode goes on while this one waits for its editing");
 givePass(s,s.time()+3600000);const job=(await (await runnerRequest({env:s.env,request:ask(PASS,{action:"job"})},{now:s.time()})).json()).job;
 assert.equal(job.label,"L'ultimo minuto · 1");assert.deepEqual(job.cast.map(c=>c.nome),["Mira","Tic"]);
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");assert.equal((await s.tick({idle:false})).did,"nothing");
 s.later(EVERY);assert.deepEqual(await s.tick({idle:false}),{did:"started",episode:3,story:1});
 const m=materials("idea",{numero:2},[{titolo:"a",perduto:"b",riassunto:"Mira trova una lancetta."}],{id:1,kind:"season",total:3,plan:plan(3)});
 assert.equal(m.stagione.episodio,2);assert.match(m.trama_di_questo_episodio,/numero 2/);assert.deepEqual(m.gia_successo,["Mira trova una lancetta."]);
 const snap=await studioSnapshot(s.db,s.time());assert.equal(snap.stories[0].made,2);assert.equal(snap.stories[0].people[0].drawn,true);assert.equal(snap.episodes[0].story,1);
 await post(s,{stop:1});assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=3").get().stage,"stopped");assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=2").get().stage,"ready");
 s.later(EVERY);assert.deepEqual(await s.tick({idle:false}),{did:"started",episode:4},"then the studio chooses by itself again");
});
test("a plan with somebody else's characters or the wrong number of episodes goes back",()=>{
 const p=x=>PLAN.check(PLAN.parse(JSON.stringify(x)),{episodi:3}).join(" ");assert.equal(p(plan(3)),"");assert.match(p(plan(4)),/ne servono 3/);assert.match(p({...plan(3),mondo:"Come in Naruto"}),/altri/);
 const series=seriesOf({id:7,plan:PLAN.parse(JSON.stringify(plan(3)))});assert.equal(series.portraits[1].episode,-7);assert.match(drawingPrompt({inquadratura:"close-up",chi:["Mira"],disegno:"x"},null,series),/teal and gold[^]*black braid/);
});
