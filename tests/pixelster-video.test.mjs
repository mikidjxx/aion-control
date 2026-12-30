import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {AGNES_TEST_FRAME} from "../src/agnes-diagnostic-frame.mjs";
import {queueClipOnce,clipTick,clipJobs,FREE_READ} from "../src/agnes.mjs";
import {pixelsterAvailability,PIXELSTER_VIDEO_MODEL} from "../src/pixelster.mjs";
import {runStudioMediaDiagnostic,mediaSnapshot} from "../src/studio-media-providers.mjs";
const now=FREE_READ-86400000;
const mp4=new Uint8Array(6000);mp4.set(new TextEncoder().encode("ftyp"),4);
const png=new Uint8Array(80);png.set([137,80,78,71,13,10,26,10]);
test("PixelSter image and video are separately verified, sharing the same free allowance, and video is used in real clip queue",async()=>{
 const DB=database(),films=new Map(),env={DB,AION_PIXELSTER_ENABLED:"true",VIDEO:{list:async()=>({keys:[],list_complete:true}),put:async(k,v)=>films.set(k,v),get:async k=>films.get(k)??null}};
 let videoCalls=0,imageCalls=0;
 const fetcher=async(url,o)=>{
  if(url.endsWith("/api/tti")){imageCalls++;return Response.json({success:true,imageUrl:"https://freeapi.pro/image.png"})}
  if(url.endsWith("/image.png"))return new Response(png);
  if(url.endsWith("/api/ptv")){videoCalls++;const b=JSON.parse(o.body);assert.equal(b.ratio,"9:16");assert.equal(b.duration,5);assert.match(b.imageBase64,/^data:image\/jpeg;base64,/);return Response.json({success:true,videoUrl:"https://freeapi.pro/a.mp4"})}
  assert.equal(url,"https://freeapi.pro/a.mp4");return new Response(mp4);
 };
 await queueClipOnce(DB,{episode:1,name:"s01",data:AGNES_TEST_FRAME,prompt:"Original cartoon",seconds:4},now);
 assert.equal((await clipTick(env,{now,clock:()=>now,fetcher})).did,"nothing");assert.equal(videoCalls,0);
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now,fetcher})).id,"pixelster_image");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now+120000,fetcher})).id,"pixelster_video");
 const state=(await mediaSnapshot(DB,env,now+120000)).find(x=>x.id==="pixelster_video");assert.equal(state.state,"verified");assert.equal(state.model,PIXELSTER_VIDEO_MODEL);assert.equal((await pixelsterAvailability(DB,now+120000)).used,2);
 assert.equal((await clipTick(env,{now:now+240000,clock:()=>now+240000,fetcher})).did,"ready");
 assert.equal((await clipJobs(DB,1))[0].number,"pixelster");assert.equal(films.get("clip:1:s01").length,6000);assert.equal(videoCalls,2);assert.equal(imageCalls,1);assert.equal((await pixelsterAvailability(DB,now+240000)).used,3);
});
