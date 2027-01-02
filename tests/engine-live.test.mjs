import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {database} from "./helpers/d1.mjs";
import {validateEngineLive,reportEngineLive,engineLiveSnapshot,controlPanelRequest,
 queueEngineJob,ENGINE_LIVE_PATH,ENGINE_PREVIEW_MAX} from "../src/control-panel.mjs";

const thumb=n=>"data:image/jpeg;base64,"+Buffer.from("frame-"+n).toString("base64");
const report=(over={})=>({job:{id:"job-1",title:"Gara vulcano"},mode:"gara",template:"gara",
 brief:"Fotofinish papera vs criceto",phase:"render",scene:3,shot:"sorpasso",
 frame:412,total_frames:750,eta_s:95,elapsed_s:140,
 workers:[{name:"render-1",state:"attivo",detail:"frame 412"}],
 queue:[{id:"job-2",title:"Arena",mode:"arena"}],
 log:["Regista: pronto","Render scena 3"],preview:{frame:412,image:thumb(412)},...over});

test("contratto stato live: campi normalizzati, percento dai frame, alias fasi",()=>{
 const s=validateEngineLive(report(),1000);
 assert.equal(s.phase,"render");assert.equal(s.status,"running");
 assert.equal(s.percent,54.9);assert.equal(s.updated_at,1000);
 assert.equal(validateEngineLive({phase:"director"},0).phase,"regista");
 assert.equal(validateEngineLive({phase:"done"},0).status,"done");
 assert.equal(validateEngineLive({phase:"done"},0).percent,100);
 assert.throws(()=>validateEngineLive({phase:"boh"}),/Invalid phase/);
 assert.throws(()=>validateEngineLive(null),/Invalid live state/);
 // Log e code tagliati, anteprime troppo grandi scartate.
 const big=validateEngineLive(report({log:Array(50).fill("riga"),
  preview:{frame:1,image:"data:image/jpeg;base64,"+"A".repeat(60000)}}),0);
 assert.equal(big.log.length,30);assert.equal(big.previews.length,0);
});

test("scheda video virtuale: stato vgpu normalizzato, mai GPU finta",()=>{
 const s=validateEngineLive(report({vgpu:{backend:"vgpu_25d (software-GPU)",
  gpu_reale:false,encoder:"libx264",encoder_hardware:false,cpu_core:4,
  ram_disponibile_mb:900,worker_consigliati:2,workers:3,quality:"draft",
  cache:{primo_piano_dof:{hit:10,miss:2,hit_rate:0.833,bytes:1234}},
  verdetto_it:"GPU reale: NO",extra:"scartato"}}),1000);
 assert.equal(s.vgpu.gpu_reale,false);assert.equal(s.vgpu.encoder,"libx264");
 assert.equal(s.vgpu.quality,"draft");assert.equal(s.vgpu.cache.primo_piano_dof.hit,10);
 assert.equal(s.vgpu.extra,undefined);
 assert.equal(validateEngineLive(report({vgpu:"finta"}),0).vgpu,null);
 assert.equal(validateEngineLive(report({vgpu:{quality:"ultra"}}),0).vgpu.quality,null);
 const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
 assert.ok(html.includes("Scheda video virtuale"));
 assert.ok(html.includes("Nessuna GPU fisica"));
});

test("live solo con report fresco: runner spento detto chiaro, mai finto",async()=>{
 const db=database(),env={DB:db};
 const none=await engineLiveSnapshot(env,1000);
 assert.equal(none.live,false);assert.equal(none.state,null);
 assert.match(none.hint,/Nessun runner/);
 await reportEngineLive(db,report(),10000);
 const fresh=await engineLiveSnapshot(env,15000);
 assert.equal(fresh.live,true);assert.equal(fresh.age_s,5);
 assert.equal(fresh.state.job.title,"Gara vulcano");
 const stale=await engineLiveSnapshot(env,10000+61000);
 assert.equal(stale.live,false);assert.equal(stale.age_s,61);
 assert.match(stale.hint,/non è live/);
 // Completato fresco: non "live", ma esito vero.
 await reportEngineLive(db,report({phase:"completato",frame:750}),200000);
 const done=await engineLiveSnapshot(env,205000);
 assert.equal(done.live,false);assert.equal(done.state.percent,100);
 assert.match(done.hint,/completato/);
});

test("anteprime accumulate con limite, nuovo job riparte pulito, coda dal sito",async()=>{
 const db=database(),env={DB:db};
 await queueEngineJob(db,{title:"Prossimo video",mode:"arena"},1000);
 for(let f=1;f<=10;f++)
  await reportEngineLive(db,report({frame:f*10,preview:{frame:f*10,image:thumb(f)}}),f*1000);
 let snap=await engineLiveSnapshot(env,11000);
 assert.equal(snap.state.previews.length,ENGINE_PREVIEW_MAX);
 assert.equal(snap.state.previews.at(-1).frame,100);
 assert.equal(snap.queuedJobs.length,1);
 assert.equal(snap.queuedJobs[0].title,"Prossimo video");
 await reportEngineLive(db,report({job:{id:"job-9",title:"Altro"},preview:{frame:1,image:thumb(1)}}),20000);
 snap=await engineLiveSnapshot(env,21000);
 assert.equal(snap.state.previews.length,1);
});

test("endpoint: lettura solo dashboard, report con token runner o dashboard",async()=>{
 const db=database(),env={DB:db,AION_VIEW_TOKEN:"dash",ENGINE_RUNNER_TOKEN:"runner"};
 const call=(method,auth,body)=>controlPanelRequest({env,request:new Request(
  "https://x"+ENGINE_LIVE_PATH,{method,headers:auth?{Authorization:"Bearer "+auth}:{},
   body:body?JSON.stringify(body):undefined})},5000);
 assert.equal((await call("GET")).status,401);
 assert.equal((await call("GET","runner")).status,401); // il runner non legge la dashboard
 assert.equal((await call("POST","sbagliato",report())).status,401);
 assert.equal((await call("POST","runner",report())).status,200);
 assert.equal((await call("POST","dash",report({frame:500}))).status,200);
 const ok=await call("GET","dash");
 assert.equal(ok.status,200);
 const body=await ok.json();
 assert.equal(body.live,true);assert.equal(body.state.frame,500);
 assert.equal((await call("POST","runner",{phase:"boh"})).status,400);
});

test("pagina monitor live collegata al flusso Crea, con auto-refresh",()=>{
 const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
 for(const text of ["engine-live","Motore live","Guarda il motore live",
  "Il cartone mentre nasce","Runner spento · nessun render in corso","Live adesso",
  "Ultimo frame renderizzato","Log del motore","Chi sta lavorando",
  "Prossimi video in coda","api('engine-live')"])
  assert.ok(html.includes(text),text);
 assert.match(html,/setInterval\(\(\)=>\{if\(!document\.hidden&&d&&page==='engine-live'\)engineLiveData\(\)\},3000\)/);
 const docs=fs.readFileSync(new URL("../docs/motore-live.md",import.meta.url),"utf8");
 for(const field of ["job","mode","brief","phase","scene","frame","total_frames",
  "percent","eta_s","elapsed_s","workers","queue","log","preview","updated_at"])
  assert.ok(docs.includes("`"+field+"`"),field);
});

test("rack tool animazione/software: stati onesti normalizzati",()=>{
 const s=validateEngineLive(report({software_rack:{engine:"aion-software-studio-v2",
  counts:{pronto:6,mancante:12,troppo_pesante:1,da_verificare:0},
  system:{ram_available_mb:1400},
  tools:[{id:"pencil2d",name:"Pencil2D",status:"pronto",status_label_it:"PRONTO",
    version:"0.7.2",source:"portable workspace/tools",phases:["animation"]},
   {id:"synfig",name:"Synfig Studio",status:"mancante",status_label_it:"mancante",phases:["animation"]},
   {id:"finto",name:"Finto",status:"prontissimo",phases:[]}],
  routes:[{phase:"animation",phase_label_it:"Animazione personaggi",
    chosen:"blender",chosen_label_it:"Blender",reason_it:"primo pronto"}]}}),1000);
 assert.equal(s.tool_rack.counts.pronto,6);
 assert.equal(s.tool_rack.tools[0].status,"pronto");
 assert.equal(s.tool_rack.tools[1].status,"mancante");
 assert.equal(s.tool_rack.tools[2].status,"da_verificare"); // mai pronto finto
 assert.equal(s.tool_rack.routes[0].chosen,"blender");
 assert.equal(s.tool_rack.ram_disponibile_mb,1400);
 assert.equal(validateEngineLive(report({software_rack:"x"}),0).tool_rack,null);
 const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
 assert.ok(html.includes("Tool di animazione e software"));
 assert.ok(html.includes("Nessun tool finto"));
});
