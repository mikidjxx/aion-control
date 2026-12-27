import test from "node:test";
import assert from "node:assert/strict";
import {askClip,readClip,AGNES_API,AGNES_MODEL,FREE_READ} from "../src/agnes.mjs";
const mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);
const scene={key:"sk-secret",first:"https://aion.example/a.jpg",prompt:"It runs.",seconds:2.9,now:FREE_READ-1};
test("only the free model is asked for, upright and for at least four seconds",async()=>{
 let sent;const id=await askClip({...scene,fetcher:async(url,init)=>{assert.equal(url,AGNES_API+"/v1/videos");assert.equal(init.headers.Authorization,"Bearer sk-secret");sent=JSON.parse(init.body);return Response.json({id:"task_1",video_id:"video_1"})}});
 assert.equal(id,"video_1");assert.deepEqual(sent,{model:"agnes-video-2.5-flash",prompt:"It runs.",mode:"keyframe",first_frame:scene.first,seconds:"4",size:"720P",aspect_ratio:"9:16",seed:1,n:1});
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
