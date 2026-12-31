import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {VIDEO_SOURCES,SECONDARY_COMBOS,DISABLED_AI,validateImport,registerImport,enqueuePublish,
 validateEngineParams,queueEngineJob,controlSnapshot,controlPanelRequest,openImportUpload,resumeImportUpload,receiveImportPart} from "../src/control-panel.mjs";

test("only direct video sources are primary and secondary combos are manual only",()=>{
 assert.ok(VIDEO_SOURCES.every(s=>s.kind==="direct"));
 assert.deepEqual(VIDEO_SOURCES.map(s=>s.id),["muse","engine25d","chatgpt","claude","upload"]);
 assert.ok(SECONDARY_COMBOS.length>=3);
 assert.ok(SECONDARY_COMBOS.every(c=>c.automatic===false&&c.manualOnly===true));
 assert.ok(DISABLED_AI.some(a=>a.flag==="AION_TEXT_ENGINES"));
});

test("imports are validated and registered",async()=>{
 assert.throws(()=>validateImport({source:"muse",title:"x"}),/Missing video/);
 assert.throws(()=>validateImport({source:"muse",title:"x",url:"http://example.com/v.mp4"}),/Invalid url/);
 const db=database();
 const row=await registerImport(db,{source:"chatgpt",title:"Gara pazza",filename:"gara.mp4",bytes:1234,seconds:45},1000);
 assert.equal(row.state,"imported");
 const snap=await controlSnapshot({DB:db},2000);
 assert.equal(snap.imports[0].title,"Gara pazza");
 assert.equal(snap.channels[0].state,"da collegare su Buffer");
});

test("publishing queue never fakes a send without a connected channel or public url",async()=>{
 const db=database();
 const local=await registerImport(db,{source:"muse",title:"Locale",filename:"a.mp4"},1000);
 assert.equal((await enqueuePublish(db,{import_id:local.id,channels:["youtube"]},{},2000)).state,"needs_public_url");
 const remote=await registerImport(db,{source:"claude",title:"Remoto",url:"https://example.com/a.mp4"},3000);
 assert.equal((await enqueuePublish(db,{import_id:remote.id,channels:["youtube","tiktok","instagram"]},{},4000)).state,"connect_channel");
 assert.equal((await enqueuePublish(db,{import_id:remote.id,channels:["youtube"]},{BUFFER_API_KEY:"x"},5000)).state,"queued");
 await assert.rejects(()=>enqueuePublish(db,{import_id:999,channels:["youtube"]},{}),/Import not found/);
});

test("engine parameters are bounded and jobs queue with a local command",async()=>{
 assert.throws(()=>validateEngineParams({duration:999}),/Invalid duration/);
 assert.throws(()=>validateEngineParams({mood:"spazio"}),/Invalid mood/);
 const db=database();
 const job=await queueEngineJob(db,{title:"Prova",lines:"Ciao\nVia!",duration:8,mood:"festa"},1000);
 assert.equal(job.state,"queued");
 assert.match(job.command,/autonomous_25d\.py/);
 assert.deepEqual(job.params.lines,["Ciao","Via!"]);
});

test("control panel API requires the dashboard token",async()=>{
 const db=database(),env={DB:db,AION_VIEW_TOKEN:"segreto"};
 const denied=await controlPanelRequest({env,request:new Request("https://x/api/control-panel")});
 assert.equal(denied.status,401);
 const ok=await controlPanelRequest({env,request:new Request("https://x/api/control-panel",{headers:{Authorization:"Bearer segreto"}})});
 assert.equal(ok.status,200);
 assert.match((await ok.json()).objective,/Fare video direttamente/);
});

test("direct browser upload stores chunks in KV, resumes and becomes playable",async()=>{
 const db=database(),store=new Map();
 const env={DB:db,AION_VIEW_TOKEN:"segreto",VIDEO:{
  list:async()=>({keys:[...store.keys()].map(name=>({name})),list_complete:true}),
  put:async(k,v)=>store.set(k,v),get:async k=>store.get(k)??null,delete:async k=>store.delete(k)}};
 const bytes=5*1048576+1234; // due pezzi: 5 MiB + resto
 const open=await openImportUpload(env,{source:"muse",title:"Gara",filename:"gara.mp4",bytes,seconds:45},1000);
 assert.equal(open.parts,2);assert.equal(open.state,"uploading");
 const put=(part,data)=>receiveImportPart({env,request:new Request(
  "https://x/api/video-imports/part?id="+open.id+"&version="+open.version+"&part="+part,
  {method:"PUT",headers:{Authorization:"Bearer segreto","Content-Length":String(data.byteLength)},body:data})},2000);
 // Primo pezzo, poi "cade la connessione": la ripresa dice cosa manca.
 assert.equal((await (await put(0,new Uint8Array(5*1048576))).json()).state,"uploading");
 const resume=await resumeImportUpload(env,{id:open.id});
 assert.equal(resume.got,1);
 const done=await (await put(1,new Uint8Array(1234))).json();
 assert.equal(done.state,"imported");
 assert.equal(store.size,2);
 const snap=await controlSnapshot(env,3000);
 assert.match(snap.imports[0].src,/^\/api\/studio\/video\/[0-9a-f]{32}\.mp4\?/);
 // In coda canali senza URL pubblico: il file è già nello storage del sito.
 assert.equal((await enqueuePublish(db,{import_id:open.id,channels:["youtube"]},{BUFFER_API_KEY:"x"},4000)).state,"queued");
 // Pezzo sbagliato e senza token vengono rifiutati.
 assert.equal((await receiveImportPart({env,request:new Request("https://x/api/video-imports/part?id="+open.id+"&version="+open.version+"&part=0",{method:"PUT",body:new Uint8Array(3)})})).status,401);
});
