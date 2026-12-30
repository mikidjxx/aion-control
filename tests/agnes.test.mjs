import test from "node:test";
import assert from "node:assert/strict";
import {askClip,readClip,AGNES_API,AGNES_MODEL,FREE_READ} from "../src/agnes.mjs";
const mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);
const scene={key:"sk-secret",first:"https://aion.example/a.jpg",prompt:"It runs.",seconds:2.9,now:FREE_READ-1};
test("only the free model is asked for, and for at least four seconds",async()=>{
 let sent;const id=await askClip({...scene,fetcher:async(url,init)=>{assert.equal(url,AGNES_API+"/v1/videos");assert.equal(init.headers.Authorization,"Bearer sk-secret");sent=JSON.parse(init.body);return Response.json({id:"task_1",video_id:"video_1"})}});
 assert.equal(id,"video_1");assert.deepEqual(sent,{model:"agnes-video-2.5-flash",prompt:"It runs.",mode:"keyframe",first_frame:scene.first,seconds:"4",size:"720P",seed:1,n:1});
});
test("nothing leaves without a key or once the free price has to be read again",async()=>{
 const fetcher=()=>assert.fail("no call");
 await assert.rejects(askClip({...scene,key:"",fetcher}),/agnes_no_key/);await assert.rejects(askClip({...scene,now:FREE_READ,fetcher}),/agnes_price_unread/);
});
test("a clip is waited for, then fetched without showing the key to the other host",async()=>{
 const answers=[{status:"in_progress",progress:40},{status:"completed",url:"https://files.example/a.mp4"}],fetcher=async(url,init)=>{
  if(url.startsWith("https://files.example/")){assert.equal(init.headers,undefined);return new Response(mp4)}
  assert.ok(url.includes("video_id=video_1&model_name="+AGNES_MODEL));return Response.json(answers.shift())};
 assert.equal(await readClip({key:"sk-secret",id:"video_1",fetcher}),null);assert.equal((await readClip({key:"sk-secret",id:"video_1",fetcher})).length,6000);
});
test("a refusal says why and never shows the key",async()=>{
 await assert.rejects(askClip({...scene,fetcher:async()=>new Response("no balance for sk-secret",{status:402})}),e=>e.message==="agnes_402"&&e.says==="no balance for (key)");
 await assert.rejects(readClip({key:"k",id:"video_1",fetcher:async()=>Response.json({status:"failed",error:{message:"bad picture"}})}),e=>e.message==="agnes_failed"&&/bad picture/.test(e.says));
});


test("an ambiguous submission never requests another generation, and the next scene proceeds",async()=>{
 const {queueClipOnce,clipTick,clipJobs}=await import("../src/agnes.mjs"),{database}=await import("./helpers/d1.mjs");
 const DB=database(),now=FREE_READ-86400000,env={DB,AGNES_API_KEY:"fake",VIDEO:{}},data=btoa("a".repeat(3000));
 for(const name of ["s01","s02"])await queueClipOnce(DB,{episode:1,name,data,prompt:"Original cartoon animation"},now);
 let requests=0,clock=now;
 const fetcher=async()=>{requests++;if(requests===1){clock+=5000;throw new TypeError("network")}return Response.json({video_id:"video_2"})};
 assert.equal((await clipTick(env,{now,clock:()=>clock,fetcher})).error,"agnes_submission_uncertain");
 clock=now+64999;assert.equal((await clipTick(env,{now:clock,clock:()=>clock,fetcher})).did,"nothing");
 clock++;assert.equal((await clipTick(env,{now:clock,clock:()=>clock,fetcher})).did,"asked");
 const rows=await clipJobs(DB,1);
 assert.equal(rows[0].state,"failed");assert.equal(rows[1].number,"video_2");assert.equal(requests,2);
});
test("a failed polling authorization preserves an accepted job ID and prevents resubmission",async()=>{
 const {queueClipOnce,clipTick,clipJobs}=await import("../src/agnes.mjs"),{database}=await import("./helpers/d1.mjs");
 const DB=database(),now=FREE_READ-86400000,env={DB,AGNES_API_KEY:"fake",VIDEO:{}};
 await queueClipOnce(DB,{episode:1,name:"s01",data:btoa("a".repeat(3000)),prompt:"Original cartoon"},now);
 let posts=0;
 const fetcher=async(url,o)=>o.method==="POST"?(posts++,Response.json({video_id:"video_1"})):new Response("unavailable",{status:402});
 assert.equal((await clipTick(env,{now,fetcher})).did,"asked");
 assert.equal((await clipTick(env,{now:now+60000,fetcher})).did,"stopped");
 const row=(await clipJobs(DB,1))[0];assert.equal(row.state,"making");assert.equal(row.number,"video_1");assert.equal(posts,1);
});
test("legacy parallel configuration still dispatches only one video provider",async()=>{
 const {queueClipOnce,clipTick,clipJobs}=await import("../src/agnes.mjs"),{database}=await import("./helpers/d1.mjs");
 const DB=database(),now=FREE_READ-86400000,films=new Map(),env={DB,AGNES_API_KEY:"fake",HF_TOKEN:"hf_fake",AION_MEDIA_PARALLEL:"true",VIDEO:{list:async()=>({keys:[...films.keys()].map(name=>({name})),list_complete:true}),put:async(k,v)=>films.set(k,v),get:async k=>films.get(k)??null}};
 for(const name of ["s01","s02"])await queueClipOnce(DB,{episode:1,name,data:btoa("a".repeat(3000)),prompt:name},now);
 let agnesStarted=false,hfStarted=false;
 const fetcher=async(url,o)=>{
  if(url===AGNES_API+"/v1/videos"){agnesStarted=true;return Response.json({video_id:"video_1"})}
  if(url.endsWith("/zero-gpu/quota"))return Response.json({base:300,current:200,runs:{remaining:8,limit:8}});
  if(url.endsWith("/upload"))return Response.json(["/tmp/a.jpg"]);
  if(url.endsWith("/call/generate_video")){hfStarted=true;return Response.json({event_id:"0123456789"})}
  return new Response(url.includes("/file=")?mp4:'event: complete\ndata: [{"video":{"path":"/tmp/b.mp4"}}]\n\n');
 };
 const x=await clipTick(env,{now,fetcher});assert.equal(agnesStarted,false);assert.equal(hfStarted,true);
 assert.deepEqual((await clipJobs(DB,1)).map(x=>x.state).sort(),["ready","waiting"]);assert.equal(x.did,"ready");
});


test("direct HF is preferred, an exhausted quota rotates to Agnes after a full minute",async()=>{
 const {queueClipOnce,clipTick,clipJobs}=await import("../src/agnes.mjs"),{database}=await import("./helpers/d1.mjs");
 const DB=database(),now=FREE_READ-86400000,env={DB,AGNES_API_KEY:"fake",HF_TOKEN:"hf_fake",VIDEO:{}};
 await queueClipOnce(DB,{episode:1,name:"s01",data:btoa("a".repeat(3000)),prompt:"Original cartoon"},now);
 const calls=[];
 const fetcher=async url=>{
  calls.push(url);
  if(url.endsWith("/zero-gpu/quota"))return Response.json({base:300,current:0,runs:{remaining:0,limit:8}});
  assert.equal(url,AGNES_API+"/v1/videos");return Response.json({video_id:"video_1"});
 };
 await clipTick(env,{now,clock:()=>now,fetcher});assert.equal(calls.length,1);
 await clipTick(env,{now:now+59999,clock:()=>now+59999,fetcher});assert.equal(calls.length,1);
 assert.equal((await clipTick(env,{now:now+60000,clock:()=>now+60000,fetcher})).did,"asked");
 assert.equal(calls.length,2);assert.equal((await clipJobs(DB,1))[0].number,"video_1");
});

test("official LTX I2V sends a portrait with explicit bounded duration and no enhancement or automatic length",async()=>{
 const {moveLtxScene,HF_LTX_SPACE}=await import("../src/hf-motion.mjs");
 const picture=btoa("original frame"),seen=[];let admitted=0;
 const fetcher=async(url,o)=>{
  seen.push(url);assert.ok(url.startsWith(HF_LTX_SPACE+"/"));
  if(url.endsWith("/upload"))return Response.json(["/tmp/frame.jpg"]);
  if(url.endsWith("/call/run")){
   const x=JSON.parse(o.body).data;
   assert.deepEqual(x,["Original cartoon action",{path:"/tmp/frame.jpg",meta:{_type:"gradio.FileData"}},896,512,3,7,"conv",false,false,false]);
   assert.equal(admitted,1);return Response.json({event_id:"abcdefgh"});
  }
  return new Response(url.includes("/file=")?mp4:'event: complete\ndata: [{"video":{"path":"/tmp/ltx.mp4"}}]\n\n');
 };
 const x=await moveLtxScene({token:"hf_test",picture,prompt:"Original cartoon action",seconds:20,seed:7,fetcher,admit:async()=>{admitted++;return true}});
 assert.equal(x.length,mp4.length);assert.equal(seen.length,4);
 await assert.rejects(moveLtxScene({token:"hf_test",picture,prompt:"x",fetcher:()=>assert.fail("no request")}),/hf_admission_denied/);
});

test("LTX uncertain Gradio completion is not submitted a second time",async()=>{
 const {moveLtxScene}=await import("../src/hf-motion.mjs");
 let posts=0;
 const fetcher=async(url,o)=>{
  if(url.endsWith("/upload"))return Response.json(["/tmp/frame.jpg"]);
  if(o.method==="POST"){posts++;return Response.json({event_id:"abcdefgh"})}
  return new Response("event: error\ndata: null\n\n");
 };
 await assert.rejects(moveLtxScene({token:"hf_test",picture:btoa("picture"),prompt:"cartoon",fetcher,admit:async()=>true}),/hf_error/);
 assert.equal(posts,1);
});

test("failed PixelSter generation retains the scene and rotates to Agnes in one minute",async()=>{
 const {queueClipOnce,clipTick,clipJobs}=await import("../src/agnes.mjs"),{database}=await import("./helpers/d1.mjs");
 const {PIXELSTER_VIDEO_MODEL}=await import("../src/pixelster.mjs");
 const DB=database(),now=FREE_READ-86400000,env={DB,AION_PIXELSTER_ENABLED:"true",AGNES_API_KEY:"fake",VIDEO:{list:async()=>({keys:[],list_complete:true})}};
 await DB.prepare("CREATE TABLE IF NOT EXISTS studio_media_checks (capability TEXT PRIMARY KEY,model TEXT,state TEXT,updated_at INTEGER,started_at INTEGER)").run();
 await DB.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,started_at) VALUES('pixelster_video',?,'verified',?,?)").bind(PIXELSTER_VIDEO_MODEL,now,now).run();
 await queueClipOnce(DB,{episode:1,name:"s01",data:"/9j/"+btoa("abc".repeat(1000)),prompt:"Original cartoon"},now);
 const urls=[];
 const fetcher=async url=>{urls.push(url);return url.includes("freeapi.pro")?new Response("unavailable",{status:503}):Response.json({video_id:"video_2"});};
 await clipTick(env,{now,clock:()=>now,fetcher});
 assert.equal((await clipJobs(DB,1))[0].state,"waiting");
 await clipTick(env,{now:now+59999,clock:()=>now+59999,fetcher});assert.equal(urls.length,1);
 await clipTick(env,{now:now+60000,clock:()=>now+60000,fetcher});
 assert.deepEqual(urls,["https://freeapi.pro/api/ptv",AGNES_API+"/v1/videos"]);assert.equal((await clipJobs(DB,1))[0].number,"video_2");
});

test("official distilled LTX Fast I2V selects image mode and the bounded portrait settings",async()=>{
 const {moveLtxFastScene,HF_LTX_FAST_SPACE}=await import("../src/hf-motion.mjs");
 let posts=0,admitted=0;
 const fetcher=async(url,o)=>{
  assert.ok(url.startsWith(HF_LTX_FAST_SPACE+"/"));
  if(url.endsWith("/upload"))return Response.json(["/tmp/frame.jpg"]);
  if(url.endsWith("/call/image_to_video")){
   posts++;const x=JSON.parse(o.body).data;
   assert.equal(x[0],"Original cartoon");assert.equal(x[2].path,"/tmp/frame.jpg");
   assert.deepEqual(x.slice(3),[null,896,512,"image-to-video",4,9,7,false,3,false]);assert.equal(admitted,1);
   return Response.json({event_id:"abcdefgh"});
  }
  return new Response(url.includes("/file=")?mp4:'event: complete\ndata: [{"video":{"path":"/tmp/ltx.mp4"}}]\n\n');
 };
 const x=await moveLtxFastScene({token:"hf_test",picture:btoa("picture"),prompt:"Original cartoon",seconds:20,seed:7,fetcher,admit:async()=>{admitted++;return true}});
 assert.equal(x.length,mp4.length);assert.equal(posts,1);
});
