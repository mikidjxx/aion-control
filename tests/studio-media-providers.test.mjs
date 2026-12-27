import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {scoutProviders} from "../manager/scout-providers.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {inventory} from "../manager/accounting.mjs";
import {runStudioMediaDiagnostic,mediaSnapshot,drawFreeAI,talosEyes} from "../src/studio-media-providers.mjs";
import {CLIP_BYTES,CLIP_BUDGET,reserveClipStorage,storeClip,videoCapacity} from "../src/studio-kv-budget.mjs";
const now=Math.floor(Date.now()/86400000)*86400000+12*3600000,clock=()=>now,png="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAIAAAAlC+aJAAAAb0lEQVR4nO3PAQkAAAyEwO9feoshgnABdLep8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3I8QUNyPEFDcjxBQ3IPanc8OLDQitxAAAAAElFTkSuQmCC";
async function setup(name){
 const db=database();await ensureInfrastructure(db);await syncIntegrationKnowledge(db);await syncContracts(db);
 db.sql.prepare("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider=?").run(name);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run(name,new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),scoutProviders[name].model);
 return {DB:db,AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_SCOUT_KEYS:JSON.stringify({[name]:{key:"fake",freeOnly:true}})};
}
test("Free.ai draws only after a capability-specific test and shares the daily quota",async()=>{
 const env=await setup("freeai");let calls=0;
 const fetcher=async(url,o)=>{calls++;assert.equal(url,"https://api.free.ai/v1/image/generate/");assert.equal(JSON.parse(o.body).model,"sdxl");assert.equal(o.redirect,"error");return Response.json({image_url:png})};
 assert.equal(await drawFreeAI(env,"test",{fetcher,clock}),null);
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 assert.equal((await mediaSnapshot(env.DB))[0].state,"verified");
 assert.equal(await drawFreeAI(env,"test",{fetcher,clock}),null);
 assert.ok(await drawFreeAI(env,"test",{fetcher,clock:()=>now+60000}));
 const {day,drawings}=scoutProviders.freeai;let minute=2;
 for(;minute<day-drawings+1;minute++)assert.equal(await reserveProvider(env,"freeai",now+minute*60000),false,"text finds only the calls not kept for pictures");
 for(let i=2;i<day;i++)assert.ok(await drawFreeAI(env,"test",{fetcher,clock:()=>now+(minute+i)*60000}));
 assert.equal(await drawFreeAI(env,"test",{fetcher,clock:()=>now+(minute+day)*60000}),null);assert.equal(calls,day);
});
test("Text engines are not offered Free.ai once only the picture calls are left",async()=>{
 const env=await setup("freeai"),{day,drawings}=scoutProviders.freeai,eligible=async i=>(await inventory(env.DB,now+i*60000)).find(p=>p.provider==="freeai").eligible;
 for(let i=0;i<day-drawings;i++){assert.equal(await eligible(i),true);assert.equal(await reserveProvider(env,"freeai",now+i*60000),true)}
 assert.equal(await eligible(day),false);assert.equal(await reserveProvider(env,"freeai",now+day*60000),false);
});
test("Talos vision is distinct from text and only sends image data to the fixed free model",async()=>{
 const env=await setup("talos");let calls=0;
 const fetcher=async(url,o)=>{calls++;assert.equal(url,scoutProviders.talos.url);assert.equal(JSON.parse(o.body).model,"llama-3.2-11b-vision:free");return Response.json({choices:[{message:{content:'{"color":"red"}'}}]})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 const v=await talosEyes(env,{role:"Review",input:[{type:"text",text:"Look"},{type:"image_url",image_url:{url:png}}]},JSON.parse,{fetcher,clock:()=>now+60000});
 assert.equal(v.engine,"talos");assert.equal(v.value.color,"red");assert.equal(calls,2);
});
test("ModelScope video is experimental, asynchronous and never submits twice",async()=>{
 const env=await setup("modelscope");let submit=0,poll=0,download=0;
 const fetcher=async(url,o)=>{
  if(url.endsWith("/videos/generations")){submit++;assert.equal(JSON.parse(o.body).model,"Wan-AI/Wan2.2-T2V-A14B-BF16");return Response.json({task_id:"film-123"})}
  if(url.endsWith("/tasks/film-123")){poll++;assert.equal(o.headers["X-ModelScope-Task-Type"],"video_generation");return Response.json({task_status:"SUCCEED",outputs:{url:"https://cdn.modelscope.ai/test.mp4"}})}
  download++;assert.equal(o.headers.Authorization,undefined);return new Response(new Uint8Array([0,0,0,24,102,116,121,112,0,0,0,0]));
 };
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"pending");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+16*60000})).state,"verified");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+32*60000})).state,"no_due_media");
 assert.deepEqual([submit,poll,download],[1,1,1]);assert.equal((await mediaSnapshot(env.DB))[2].production,false);
});
test("Untrusted asset URLs are rejected without a download or a second diagnostic",async()=>{
 const env=await setup("freeai");let calls=0;const fetcher=async()=>{calls++;return Response.json({image_url:"https://malicious.test/image.png"})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).error,"unsafe_asset_url");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+60000})).state,"no_due_media");assert.equal(calls,1);
});
test("Storage refuses incomplete inventory and counts both old assets and durable reservations",async()=>{
 const DB=database(),keys=[],env={DB,VIDEO:{list:async()=>({keys,list_complete:true}),put:async name=>keys.push({name})}};
 assert.equal((await videoCapacity({...env,VIDEO:{}},now)).available,false);
 for(let i=0;i<8;i++)keys.push({name:"clip:old:"+i});
 assert.equal(await reserveClipStorage(env,"clip:new",now),false);
 keys.length=0;
 const max=Math.floor(CLIP_BUDGET/CLIP_BYTES);for(let i=0;i<max;i++)assert.equal(await reserveClipStorage(env,"clip:"+i,now),true);
 assert.equal(await reserveClipStorage(env,"clip:overflow",now),false);
 await storeClip(env,"clip:0",new Uint8Array(100));
 assert.equal(await reserveClipStorage(env,"clip:next",now),true);
 assert.equal(await reserveClipStorage(env,"clip:next",now),false);
 assert.equal((await videoCapacity(env,now)).unknownClips,0);
});
test("A refused picture file is told apart from a refused request",async()=>{
 for(const [url,expected] of [["https://cdn.free.ai/a.png","asset_http_403"],[null,"HTTP 403"]]){
  const env=await setup("freeai"),fetcher=async u=>url&&u.includes("/image/generate")?Response.json({output_url:url}):new Response("",{status:403});
  assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).error,expected);
 }
});
