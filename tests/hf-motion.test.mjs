import test from "node:test";
import assert from "node:assert/strict";
import {moveScene,lastEvent,HF_SPACE} from "../src/hf-motion.mjs";
const mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);
const space=(stream,seen=[])=>async(url,init)=>{
 assert.ok(url.startsWith(HF_SPACE+"/"));assert.equal(init.headers.Authorization,"Bearer hf_secret");assert.equal(init.redirect,"manual");seen.push(url.slice(HF_SPACE.length));
 if(url.endsWith("/upload"))return Response.json(["/tmp/gradio/a/scene.jpg"],{headers:{"x-proxied-replica":"ab12c-x7"}});
 assert.ok(url.startsWith(HF_SPACE+"/--replicas/ab12c-x7/"),"the same copy to the end");
 if(url.endsWith("/call/generate_video")){const {data}=JSON.parse(init.body);assert.equal(data.length,9);assert.equal(data[0].path,"/tmp/gradio/a/scene.jpg");assert.equal(data[4],2);return Response.json({event_id:"0123456789abcdef"})}
 if(url.includes("/call/generate_video/"))return new Response(stream);
 return new Response(mp4)};
const scene={token:"hf_secret",picture:btoa("x".repeat(3000)),prompt:"He runs.",seconds:2};
test("a scene goes up, moves and comes back as a film",async()=>{
 const seen=[],film=await moveScene({...scene,fetcher:space('event: heartbeat\ndata: null\n\nevent: complete\ndata: [{"video":{"path":"/tmp/gradio/b/out.mp4"}},7]\n\n',seen)});
 assert.equal(film.length,6000);assert.equal(seen.at(-1),"/--replicas/ab12c-x7/gradio_api/file=/tmp/gradio/b/out.mp4");
});
test("a refusal says why and never shows the key",async()=>{
 await assert.rejects(moveScene({...scene,fetcher:space('event: error\ndata: "You have exceeded your quota hf_secret"\n\n')}),e=>e.message==="hf_error"&&/exceeded your quota \(key\)/.test(e.says));
 await assert.rejects(moveScene({...scene,token:""}),/hf_no_token/);
 await assert.rejects(moveScene({...scene,fetcher:space('event: complete\ndata: [{"path":"https://elsewhere.example/a.mp4"}]\n\n')}),/hf_no_video/);
 assert.deepEqual(await lastEvent(new Response("event: heartbeat\ndata: null\n").body),{event:"cut",data:""});
});
