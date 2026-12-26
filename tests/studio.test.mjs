import {readFile} from "node:fs/promises";
import {createHash} from "node:crypto";
import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {ensureAccounting} from "../manager/accounting.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {ROLES,checkerTask,analystTask,drawingPrompt} from "../src/studio-roles.mjs";
import {studioTick,studioSnapshot,setStudioControl,readStudioControl,nextTraining,pick,readMedia,writeMedia,materials,STUDIO_SCHEMA,STAGES,EVERY,DAILY_NEURONS,IMAGE_MODEL} from "../src/studio.mjs";
import {fromWorkshop,runnerRequest,finalCheck} from "../src/studio-runner.mjs";
import {onRequestGet,onRequestPost,onControlGet,onControlPost} from "../functions/api/studio.js";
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
// The engines answer by the trade they are asked for; every call moves the clock forward.
function studio({mark=()=>9,ai=null,draft=(_id,value)=>value}={}){
 const db=database();let clock=t0;const calls=[],inputs=[];
 const env={DB:db,AION_STUDIO:"true",AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_EDGE_ZERO_SPEND:"confirmed",AION_EDGE_MODEL:"@cf/google/gemma-4-26b-a4b-it",
  GROQ_API_KEY:"k",AION_GROQ_FREE_VERIFIED:"true",SEALION_API_KEY:"k",AION_SEALION_FREE_VERIFIED:"true",AION_SEALION_MODEL:"s",REQUESTY_API_KEY:"k",AION_REQUESTY_FREE_VERIFIED:"true",AION_REQUESTY_MODEL:"google/gemma-4-31b-it",
  AI:{run:async(model,x)=>{calls.push(model);if(model===IMAGE_MODEL)return ai?.draw?ai.draw(x):{image:"iVBO"+"RAAA".repeat(750)};return {response:JSON.stringify(ai?.look?.()??{voto:9,difetti:[],scritte:false,corpo:false}),usage:{neurons:12}}}}};
 const fetcher=async(url,init)=>{
  clock+=13000;const q=JSON.parse(init?.body??"{}"),sys=q.messages?.[0].content??"",data=q.messages?JSON.parse(q.messages[1].content):null;let a;calls.push(new URL(url).hostname);
  if(/Due versioni/.test(sys))a={A:6,B:8};else if(/Valuta il lavoro/.test(sys))a={voto:mark(calls.length),difetti:["Più concreto."]};else if(/Chiave: lezione/.test(sys))a={lezione:"Mostra un gesto preciso invece di spiegare l'emozione."};
  else if(data?.battute?.[0]?.riga)a={difetti:[{riga:2,motivo:"x"}]};else if(data?.video)a={piu_guardato:"A",piu_iscritti:"B",meno_guardato:"C"};
  else {const id=Object.keys(ROLES).find(id=>sys.includes(ROLES[id].ask));inputs.push({id,data});a=draft(id,good[id],data)}
  return Response.json({choices:[{message:{content:JSON.stringify(a)}}],usage:{total_tokens:900}});
 };
 const ready=async()=>{await ensureInfrastructure(db);await ensureAccounting(db);await syncIntegrationKnowledge(db);await syncContracts(db);db.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('groq','sealion','requesty')");for(const s of STUDIO_SCHEMA)await db.prepare(s).run()};
 const trained=()=>{for(const id of Object.keys(ROLES))db.sql.prepare("INSERT INTO studio_roles VALUES(?,2,1,'[]','{}',?)").run(id,t0)};
 return {db,env,calls,inputs,fetcher,ready,trained,tick:(x={})=>studioTick(env,{fetcher,clock:()=>clock,now:clock,...x}),later:ms=>{clock+=ms},time:()=>clock};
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
test("the variables fit the paid plan: 128 including manually configured bindings",async()=>{
 // Cloudflare Workers Paid supports 128 text/secret bindings (Free: 64). Snapshot on 2026-12-26: 23 distinct manual-only names. keep_vars preserves them.
 const manualOnly=23,text=(await readFile(new URL("../wrangler.jsonc",import.meta.url),"utf8")).replace(/^\s*\/\/.*$/gm,"");
 const vars=Object.keys(JSON.parse(text).vars);assert.ok(vars.length+manualOnly<=128,vars.length+" configured + "+manualOnly+" observed manual-only bindings");
});
test("translated keys and the guest's own name are understood",()=>{
 const s=ROLES.sceneggiatore.parse(JSON.stringify({title:"T",lines:Array.from({length:6},()=>({who:"Elio",text:"Una frase."}))}),{idea:{ospite:{nome:"Elio"}}});
 assert.equal(s.battute[0].chi,"Ospite");assert.equal(s.titolo,"T");assert.throws(()=>ROLES.sceneggiatore.parse("null",{}));
});


test("the text minimum is mandatory after previous failures",async()=>{
 const s=studio({mark:()=>6});await s.ready();s.trained();await s.tick();
 s.db.sql.exec("UPDATE studio_episodes SET tries=2");
 const r=await s.tick();assert.equal(r.moved,null);assert.match(r.error,/sotto il minimo/);
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"idea");
});
test("three images with hard faults stop the episode, not approve it or restart it immediately",async()=>{
 const s=studio({ai:{look:()=>({voto:10,difetti:["extra hand"],scritte:false,corpo:true})}});await s.ready();s.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);
 for(let i=0;i<8;i++){const r=await s.tick({idle:false});s.later(600000);if(r.error?.startsWith("image_quality_failed"))break}
 const e=s.db.sql.prepare("SELECT * FROM studio_episodes").get(),b=JSON.parse(e.body);
 assert.equal(e.stage,"stopped");assert.equal(b.disegni.s01.tries,3);assert.equal(b.disegni.s01.approved,false);
 assert.equal(await readMedia(s.db,e.id,"s01"),null);assert.equal((await s.tick({idle:false})).why,"waiting");
});
test("a vision answer missing hard-fault fields cannot approve a drawing",async()=>{
 const s=studio({ai:{look:()=>({voto:10,difetti:[]})}});await s.ready();s.trained();
 const body={idea:good.ricercatore,copione:good.sceneggiatore,tavole:good.disegnatore};
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('draw',?,?,?)").run(JSON.stringify(body),t0,t0);
 await s.tick();const r=await s.tick();
 assert.equal(r.error,"invalid_response");assert.equal(await readMedia(s.db,1,"s01"),null);
 assert.ok(s.db.sql.prepare("SELECT neurons FROM studio_days").get().neurons>=5*110,"ambiguous inspection still reserves quota");
});
test("an incomplete or nonphysical report is not ready",()=>{
 const fine={seconds:70,width:1080,height:1920,loudness:-14,peak:-1.5,black:0,silence:1,megabytes:12};
 for(const k of Object.keys(fine))assert.notEqual(finalCheck({...fine,[k]:null}).length,0,k);
 for(const k of ["black","silence","megabytes"])assert.notEqual(finalCheck({...fine,[k]:-1}).length,0,k);
});
test("an owner brief requires authentication, is bounded and cannot overwrite a pending choice",async()=>{
 const s=studio();await s.ready();
 const submit=(idea,token="v")=>onRequestPost({env:{...s.env,AION_VIEW_TOKEN:"v"},request:new Request("https://x/api/studio",{method:"POST",headers:{Authorization:"Bearer "+token},body:JSON.stringify({idea})})});
 assert.equal((await submit("Un ricordo perduto nella città","bad")).status,401);
 assert.equal((await submit("troppo breve")).status,400);
 assert.equal((await submit("x".repeat(801))).status,400);
 const idea="Un orologiaio ha perso il ricordo di una promessa.";
 assert.equal((await submit(idea)).status,202);
 assert.equal((await submit(idea)).status,202,"a repeated request is idempotent while queued");
 assert.equal((await submit("Una seconda idea da mettere in coda")).status,409);
 assert.equal((await studioSnapshot(s.db,t0)).pending_brief.idea,idea);
 const tick=await s.tick({idle:false});assert.equal(tick.did,"training","the idea cannot bypass training");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_episodes").get().n,0);
 assert.equal((await studioSnapshot(s.db,t0)).pending_brief.idea,idea);
});
test("the owner brief is consumed once, with the episode, only when the cadence allows",async()=>{
 const s=studio();await s.ready();s.trained();
 const idea="Un orologiaio ha perso il ricordo di una promessa.";
 const req=new Request("https://x/api/studio",{method:"POST",headers:{Authorization:"Bearer v"},body:JSON.stringify({idea})});
 assert.equal((await onRequestPost({env:{...s.env,AION_VIEW_TOKEN:"v"},request:req})).status,202);
 s.db.sql.prepare("INSERT INTO studio_episodes(stage,created_at,updated_at) VALUES('ready',?,?)").run(t0,t0);
 assert.equal((await s.tick({idle:false})).why,"waiting");
 s.later(EVERY);
 assert.equal((await s.tick({idle:false})).custom,true);
 const snapshot=await studioSnapshot(s.db,s.time()),ep=snapshot.episodes[0];
 assert.equal(snapshot.pending_brief,null);assert.equal(ep.brief.idea,idea);
 const body=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes WHERE id=?").get(ep.id).body);
 assert.equal(materials("idea",body).idea_di_mirko,idea);
 assert.equal(materials("script",body).idea_di_mirko,idea);
 assert.equal((await s.tick({idle:false})).did,"episode");
 assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_episodes").get().n,2);
});

test("production begins as soon as the researcher is trained, unfinished roles continue learning",async()=>{
 const s=studio();await s.ready();
 s.db.sql.prepare("INSERT INTO studio_roles VALUES(?,2,1,'[]','{}',?)").run("ricercatore",t0);
 assert.equal((await s.tick()).did,"started","do not wait for all eight");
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
 await s.tick();const bad=await s.tick();
 assert.equal(bad.moved,null);assert.match(bad.error,/titolo supera/i);assert.equal(bad.reviewed,true);
 let b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);
 assert.ok(b.feedback.idea.previous.defects.some(x=>x.includes("titolo")));assert.equal(b.feedback.idea.accepted,false);assert.equal(b.idea,undefined);
 const count=b.feedback.idea.versions;faulty=false;s.later(600000);
 const fixed=await s.tick();assert.equal(fixed.moved,"script");
 b=JSON.parse(s.db.sql.prepare("SELECT body FROM studio_episodes").get().body);
 assert.ok(s.inputs.some(x=>x.id==="ricercatore"&&x.data?.difetti_da_correggere?.some(v=>v.includes("titolo"))),"previous criticism fed to later turn");
 assert.ok(b.feedback.idea.versions>count);assert.equal(b.feedback.idea.previous,undefined);assert.equal(b.feedback.idea.accepted,true);
 const role=s.db.sql.prepare("SELECT sessions,lessons,engines FROM studio_roles WHERE role='ricercatore'").get();
 assert.equal(role.sessions,2);assert.ok(JSON.parse(role.lessons).some(x=>x.includes("Produzione")&&x.includes("titolo")));assert.ok(Object.keys(JSON.parse(role.engines)).length>0);
 const snapshot=await studioSnapshot(s.db,s.time());assert.ok(snapshot.episodes[0].feedback.idea.lesson);assert.equal(snapshot.episodes[0].feedback.idea.previous,undefined);
});
test("missing engines are a wait, not twelve rejected versions",async()=>{
 const s=studio();await s.ready();s.trained();await s.tick();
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
 s.trained();assert.equal((await s.tick()).did,"started");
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
