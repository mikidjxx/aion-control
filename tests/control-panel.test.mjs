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
 assert.match(snap.channels[0].state,/da collegare: diretto YouTube/);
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

test("upload purpose decides what happens after import",async()=>{
 const {VIDEO_PURPOSES}=await import("../src/control-panel.mjs");
 assert.deepEqual(VIDEO_PURPOSES.map(p=>p.id),["publish","review","series","archive","engine-test","other"]);
 assert.throws(()=>validateImport({source:"muse",title:"x",filename:"a.mp4",purpose:"boh"}),/Invalid purpose/);
 const db=database();
 // Revisione: in attesa, nessuna coda, pubblicazione rifiutata.
 const review=await registerImport(db,{source:"muse",title:"Da guardare",filename:"a.mp4",purpose:"review",channels:["youtube"]},1000);
 assert.equal(review.state,"awaiting_review");assert.deepEqual(review.channels,[]);
 await assert.rejects(()=>enqueuePublish(db,{import_id:review.id,channels:["youtube"]},{}),/Invalid purpose/);
 // Archivio e test motore: registrati, mai in coda.
 for(const purpose of ["archive","engine-test","series","other"]){
  const row=await registerImport(db,{source:"upload",title:purpose,filename:"a.mp4",purpose},2000);
  assert.equal(row.state,"imported");
  await assert.rejects(()=>enqueuePublish(db,{import_id:row.id,channels:["youtube"]},{}),/Invalid purpose/);
 }
 // Pubblicazione con canali scelti: accodata subito con quei canali.
 const pub=await registerImport(db,{source:"claude",title:"Pronto",url:"https://example.com/a.mp4",
  purpose:"publish",channels:["tiktok","youtube","tiktok","boh"],env:{BUFFER_API_KEY:"x"}},3000);
 assert.deepEqual(pub.channels,["tiktok","youtube"]);
 assert.equal(pub.queue.state,"queued");assert.deepEqual(pub.queue.channels,["tiktok","youtube"]);
 const snap=await controlSnapshot({DB:db},4000);
 assert.equal(snap.purposes.length,6);
 const byTitle=Object.fromEntries(snap.imports.map(v=>[v.title,v]));
 assert.equal(byTitle["Da guardare"].purposeName,"Revisione e approvazione");
 assert.deepEqual(byTitle["Pronto"].channels,["tiktok","youtube"]);
 assert.equal(snap.queue.length,2);
});

test("chunked upload completion respects purpose: review waits, publish queues chosen channels",async()=>{
 const db=database(),store=new Map();
 const env={DB:db,AION_VIEW_TOKEN:"segreto",BUFFER_API_KEY:"x",VIDEO:{
  list:async()=>({keys:[...store.keys()].map(name=>({name})),list_complete:true}),
  put:async(k,v)=>store.set(k,v),get:async k=>store.get(k)??null,delete:async k=>store.delete(k)}};
 const put=(open,data)=>receiveImportPart({env,request:new Request(
  "https://x/api/video-imports/part?id="+open.id+"&version="+open.version+"&part=0",
  {method:"PUT",headers:{Authorization:"Bearer segreto","Content-Length":String(data.byteLength)},body:data})},2000);
 const rev=await openImportUpload(env,{source:"muse",title:"Revisione",filename:"r.mp4",bytes:2000,purpose:"review"},1000);
 assert.equal((await (await put(rev,new Uint8Array(2000))).json()).state,"awaiting_review");
 const pub=await openImportUpload(env,{source:"muse",title:"Pubblica",filename:"p.mp4",bytes:2000,
  purpose:"publish",channels:["instagram"]},1000);
 const done=await (await put(pub,new Uint8Array(2000))).json();
 assert.equal(done.state,"queued");assert.deepEqual(done.queue.channels,["instagram"]);
 const snap=await controlSnapshot(env,3000);
 assert.equal(snap.queue.length,1);assert.equal(snap.queue[0].channel,"instagram");
});

test("channel queue consumer sends publish-purpose imports through Buffer, once",async()=>{
 const {importQueueTick}=await import("../src/control-panel.mjs");
 const db=database();
 const row=await registerImport(db,{source:"muse",title:"Gara",url:"https://example.com/gara.mp4",
  purpose:"publish",channels:["youtube"],env:{}},1000);
 assert.equal(row.queue.state,"connect_channel");
 // Senza chiave Buffer non si muove niente e non si finge niente.
 assert.equal((await importQueueTick({DB:db},{now:2000})).did,"nothing");
 const calls=[];
 const fetcher=async(url,init={})=>{
  const body=JSON.parse(init.body||"{}");calls.push(url);
  const json=x=>new Response(JSON.stringify(x),{status:200,headers:{"Content-Type":"application/json"}});
  if(url.includes("uploads.buffer.com"))return json({id:"asset1",status:"ready"});
  if(body.query?.includes("organizations"))return json({data:{account:{organizations:[{id:"org1",name:"AION"}]}}});
  if(body.query?.includes("channels(input"))return json({data:{channels:[
   {id:"ch1",name:"AION",displayName:"AION",service:"youtube",isDisconnected:false,isLocked:false}]}});
  if(body.query?.includes("createPost"))return json({data:{createPost:{__typename:"PostActionSuccess",post:{id:"post1"}}}});
  if(body.query?.includes("post(input"))return json({data:{post:{id:"post1",status:"sent",externalLink:"https://youtube.com/shorts/x",error:null}}});
  throw Error("unexpected "+url+" "+body.query);
 };
 const env={DB:db,BUFFER_API_KEY:"k",AION_VIEW_TOKEN:"segreto"};
 const first=await importQueueTick(env,{now:3000,fetcher});
 assert.equal(first.state,"sent_to_buffer");
 const second=await importQueueTick(env,{now:4000,fetcher});
 assert.equal(second.state,"sent");
 const snap=await controlSnapshot(env,5000);
 assert.equal(snap.queue[0].state,"sent");
 assert.equal(snap.queue[0].post_url,"https://youtube.com/shorts/x");
 assert.equal(calls.filter(u=>u.includes("uploads.buffer.com")).length,1);
});

test("upload stores preset hashtags and captions; queue carries them to Buffer",async()=>{
 const {importQueueTick}=await import("../src/control-panel.mjs");
 const db=database();
 const row=await registerImport(db,{source:"muse",title:"Caveman vs Gorilla",url:"https://example.com/arena.mp4",
  purpose:"publish",channels:["tiktok"],
  social:{contentType:"arena",lang:"en",hashtags:["#arena","#gorilla","#mio"]},env:{}},1000);
 assert.equal(row.social.contentType,"arena");
 assert.deepEqual(row.social.hashtags,["#arena","#gorilla","#mio"]);
 assert.match(row.social.captions.tiktok.text,/Made with AI\./);
 const snap=await controlSnapshot({DB:db},2000);
 assert.equal(snap.socialPresets.contentTypes.length,5);
 assert.deepEqual(snap.imports[0].social.hashtags,["#arena","#gorilla","#mio"]);
 // Default senza scelta: preset arena inglese già pronto, upload a un tocco.
 const def=await registerImport(db,{source:"upload",title:"Default",filename:"d.mp4",purpose:"archive"},3000);
 assert.equal(def.social.lang,"en");assert.ok(def.social.hashtags.includes("#aivideo"));
 assert.throws(()=>validateImport({source:"muse",title:"x",filename:"a.mp4",social:{contentType:"boh"}}),/Invalid content type/);
 // La coda manda a Buffer la caption salvata, non solo titolo e note.
 let sentText="";
 const fetcher=async(url,init={})=>{
  const body=JSON.parse(init.body||"{}");
  const json=x=>new Response(JSON.stringify(x),{status:200,headers:{"Content-Type":"application/json"}});
  if(url.includes("uploads.buffer.com"))return json({id:"asset1",status:"ready"});
  if(body.query?.includes("organizations"))return json({data:{account:{organizations:[{id:"org1",name:"AION"}]}}});
  if(body.query?.includes("channels(input"))return json({data:{channels:[
   {id:"ch1",name:"AION",displayName:"AION",service:"tiktok",isDisconnected:false,isLocked:false}]}});
  if(body.query?.includes("createPost")){sentText=body.variables.input.text;
   return json({data:{createPost:{__typename:"PostActionSuccess",post:{id:"post1"}}}});}
  throw Error("unexpected "+url);
 };
 const tick=await importQueueTick({DB:db,BUFFER_API_KEY:"k",AION_VIEW_TOKEN:"segreto"},{now:4000,fetcher});
 assert.equal(tick.state,"sent_to_buffer");
 assert.match(sentText,/#mio/);assert.match(sentText,/Made with AI\./);
});
