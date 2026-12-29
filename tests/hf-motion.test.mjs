import test from "node:test";
import assert from "node:assert/strict";
import {readQuota,quotaRest,moveScene,drawScene,HF_DRAW_SPACE,lastEvent,HF_SPACE} from "../src/hf-motion.mjs";
const mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);
const space=(stream,seen=[],lost=0)=>async(url,init)=>{
 assert.ok(url.startsWith(HF_SPACE+"/"));assert.equal(init.headers.Authorization,"Bearer hf_secret");assert.equal(init.redirect,"manual");seen.push(url.slice(HF_SPACE.length));
 if(url.endsWith("/upload"))return Response.json(["/tmp/gradio/a/scene.jpg"],{headers:{"x-proxied-replica":"c3pbze2a-2xrdb"}});
 if(!url.includes("/file="))assert.ok(url.startsWith(HF_SPACE+"/--replicas/2xrdb/"),"the same copy to the end");
 if(url.endsWith("/call/generate_video")){const {data}=JSON.parse(init.body);assert.equal(data.length,9);assert.equal(data[0].path,"/tmp/gradio/a/scene.jpg");assert.equal(data[4],2);return Response.json({event_id:"0123456789abcdef"})}
 if(url.includes("/call/generate_video/"))return new Response(stream);
 return lost-->0?new Response("no",{status:403}):new Response(mp4)};
const scene={token:"hf_secret",picture:btoa("x".repeat(3000)),prompt:"He runs.",seconds:2};
test("a scene goes up, moves and comes back as a film",async()=>{
 const seen=[],film=await moveScene({...scene,fetcher:space('event: heartbeat\ndata: null\n\nevent: complete\ndata: [{"video":{"path":"/tmp/gradio/b/out.mp4"}},7]\n\n',seen)});
 assert.equal(film.length,6000);assert.equal(seen.at(-1),"/--replicas/2xrdb/gradio_api/file=/tmp/gradio/b/out.mp4");
});
test("a film refused once is asked for again, without a new turn",async()=>{
 const seen=[],film=await moveScene({...scene,fetcher:space('event: complete\ndata: [{"video":{"path":"/tmp/gradio/b/out.mp4","url":"https://elsewhere.example/a.mp4"}},7]\n\n',seen,2)});
 assert.equal(film.length,6000);assert.equal(seen.filter(u=>u.endsWith("/call/generate_video")).length,1);
 await assert.rejects(moveScene({...scene,fetcher:space('event: complete\ndata: [{"video":{"path":"/tmp/gradio/b/out.mp4"}},7]\n\n',[],99)}),/hf_file/);
});
test("a refusal says why and never shows the key",async()=>{
 await assert.rejects(moveScene({...scene,fetcher:space('event: error\ndata: "You have exceeded your quota hf_secret"\n\n')}),e=>e.message==="hf_error"&&/exceeded your quota \(key\)/.test(e.says));
 await assert.rejects(moveScene({...scene,token:""}),/hf_no_token/);
 await assert.rejects(moveScene({...scene,fetcher:space('event: complete\ndata: [{"path":"https://elsewhere.example/a.mp4"}]\n\n')}),/hf_no_file/);
 assert.deepEqual(await lastEvent(new Response("event: heartbeat\ndata: null\n").body),{event:"cut",data:""});
});
test("a drawing is asked for with the portraits as references",async()=>{
 let inputs;const ups=[],picture=new Uint8Array(6000);picture.set([0xff,0xd8,0xff,0xe0]);
 const fetcher=async(url,init)=>{
  assert.ok(url.startsWith(HF_DRAW_SPACE+"/"));if(url.endsWith("/upload")){ups.push(url);return Response.json(["/tmp/r"+ups.length+".jpg"],{headers:{"x-proxied-replica":"a1-b2c3d"}})}
  if(url.endsWith("/call/infer")){inputs=JSON.parse(init.body).data;return Response.json({event_id:"0123456789"})}
  return url.includes("/call/")?new Response('event: complete\ndata: [{"path":"/tmp/out.jpg"},1]\n\n'):new Response(picture)};
 const b64=await drawScene({token:"hf_secret",prompt:"Two people.",refs:[btoa("a"),btoa("b")],seed:5,fetcher});
 assert.match(b64,/^\/9j\//);assert.equal(inputs.length,10);assert.equal(inputs[1].length,2);assert.equal(inputs[1][1].image.path,"/tmp/r2.jpg");assert.equal(inputs[4],false);
 assert.match(ups[1],/--replicas\/b2c3d\//,"the second reference goes to the copy that has the first");
});
test("a refusal without a reason is asked again in the queue, which gives it",async()=>{
 const run=output=>{
  const base=space("event: error\ndata: null\n\n"),seen=[];
  const fetcher=async(url,init)=>{
   if(!/\/config$|\/queue\//.test(url))return base(url,init);
   seen.push(url);assert.ok(url.startsWith(HF_SPACE+"/--replicas/2xrdb/"));assert.equal(init.headers.Authorization,"Bearer hf_secret");
   if(url.endsWith("/config"))return Response.json({dependencies:[{id:4,api_name:"other"},{id:9,api_name:"generate_video"}]});
   if(url.endsWith("/queue/join")){const b=JSON.parse(init.body);assert.equal(b.fn_index,9);assert.equal(b.data.length,9);return Response.json({event_id:"1"})}
   return new Response('data: {"msg":"estimation"}\n\ndata: '+JSON.stringify({msg:"process_completed",...output})+"\n\n")};
  return {seen,film:moveScene({...scene,fetcher})}};
 const no=run({success:false,output:{title:"ZeroGPU quota exceeded",error:"You have exceeded your GPU quota. Try again in 3:00:00"}});
 await assert.rejects(no.film,e=>e.message==="hf_error"&&/^ZeroGPU quota exceeded: /.test(e.says)&&quotaRest(e.says)===3*3600000+60000);assert.equal(no.seen.length,3);
 assert.equal((await run({success:true,output:{data:[{video:{path:"/tmp/gradio/b/out.mp4"}}]}}).film).length,6000);
});
test("when the turns of the day are over, the time of their return is added",async()=>{
 const back=new Date(Date.now()+2*3600000).toISOString(),quota={base:300,current:180,resetsAt:null,runs:{used:8,limit:8,remaining:0,resetsAt:back}},base=space("event: error\ndata: null\n\n");
 const fetcher=async(url,init)=>{
  if(url==="https://huggingface.co/api/spaces/zero-gpu/quota"){assert.equal(init.headers.Authorization,"Bearer hf_secret");return Response.json(quota)}
  if(url.endsWith("/config"))return Response.json({dependencies:[{id:9,api_name:"generate_video"}]});
  if(url.endsWith("/queue/join"))return Response.json({event_id:"1"});
  if(url.includes("/queue/data"))return new Response('data: {"msg":"process_completed","success":false,"output":{"title":"ZeroGPU quota exceeded","error":"You have exceeded your ZeroGPU runs limit"}}\n\n');
  return base(url,init)};
 await assert.rejects(moveScene({...scene,fetcher}),e=>/runs limit/.test(e.says)&&Math.abs(quotaRest(e.says)-2*3600000-60000)<5000);
 assert.deepEqual(await readQuota({token:"hf_secret",fetcher}),{seconds:{left:180,of:300,back:null},turns:{left:0,of:8,back}});
});


test("quota resets normalize seconds and milliseconds and explicit rate-limit errors get a cooldown",async()=>{
 const ms=1798512000000,back=new Date(ms).toISOString();
 assert.deepEqual(await readQuota({token:"fake",fetcher:async()=>Response.json({base:300,current:0,resetsAt:ms/1000,runs:{limit:8,remaining:0,resetsAt:ms}})}),{seconds:{left:0,of:300,back},turns:{left:0,of:8,back}});
 assert.equal(quotaRest("runs limit"),3600000);assert.equal(quotaRest("rate limit"),3600000);
});
