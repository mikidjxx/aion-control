import {svaraSpeech,freeSvaraUsage} from "../src/svara-tts.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {scoutProviders} from "../manager/scout-providers.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {inventory} from "../manager/accounting.mjs";
import {runStudioMediaDiagnostic,mediaSnapshot,drawFreeAI,talosEyes,drawPixelster} from "../src/studio-media-providers.mjs";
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
 assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="freeai_image").state,"verified");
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
 assert.deepEqual([submit,poll,download],[1,1,1]);assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="modelscope_video").production,false);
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

const svaraUsage=(used=0)=>({mode:"lots",plan:{id:"free",monthly_characters:100000},subscription:null,month:{period:new Date(now).toISOString().slice(0,7),characters_used:used,resets_at:new Date(now+32*86400000).toISOString()},balance:{characters_remaining:100000-used,total_granted:100000,lots:[{kind:"plan_grant",remaining:100000-used,expires_at:new Date(now+32*86400000).toISOString()}]}});
function svaraWav(){
 const b=new Uint8Array(4844),v=new DataView(b.buffer),set=(at,s)=>b.set(new TextEncoder().encode(s),at);
 set(0,"RIFF");v.setUint32(4,b.length-8,true);set(8,"WAVE");set(12,"fmt ");v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,24000,true);v.setUint32(28,48000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);set(36,"data");v.setUint32(40,4800,true);v.setInt16(50,120,true);return b;
}
test("Svara requires free-only account confirmation, a verified WAV and a durable reservation",async()=>{
 const env={DB:database(),SVARA_API_KEY:"fake"},calls=[];
 const fetcher=async(url,o)=>{calls.push(url);assert.equal(o.redirect,"error");assert.equal(o.headers.Authorization,"Bearer fake");if(url.endsWith("/usage"))return Response.json(svaraUsage());assert.equal(url,"https://api.kenpathlabs.com/v1/audio/speech");assert.equal(JSON.parse(o.body).response_format,"wav");return new Response(svaraWav())};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"disabled");assert.equal(calls.length,0);
 env.AION_SVARA_ZERO_SPEND="confirmed";
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="svara_tts").state,"verified");
 await assert.rejects(svaraSpeech(env,"hello","en",{fetcher,clock}),/quota_or_rate/);
 assert.equal((await svaraSpeech(env,"hello","en",{fetcher,clock:()=>now+60000})).length,4844);assert.equal(calls.length,4);
 env.DB.sql.prepare("UPDATE studio_svara_budget SET reserved=95000").run();
 await assert.rejects(svaraSpeech(env,"hello","en",{fetcher,clock:()=>now+120000}),/quota_or_rate/);assert.equal(calls.length,4);
});
test("Svara refuses paid, stale, exhausted and malformed account evidence without synthesis",async()=>{
 for(const bad of [{...svaraUsage(),plan:{id:"growth",monthly_characters:1000000}},svaraUsage(94999),{...svaraUsage(),subscription:{plan_id:"free",auto_renew:true}},{...svaraUsage(),balance:{...svaraUsage().balance,lots:[{kind:"purchase",remaining:100000,expires_at:new Date(now+86400000).toISOString()}]}},{...svaraUsage(),month:{...svaraUsage().month,period:"2000-01"}}]){
  assert.equal(freeSvaraUsage(bad,now,20),false);
  let calls=0;const env={DB:database(),SVARA_API_KEY:"fake",AION_SVARA_ZERO_SPEND:"confirmed"};
  const result=await runStudioMediaDiagnostic(env,{clock,fetcher:async url=>{calls++;assert.ok(url.endsWith("/usage"));return Response.json(bad)}});
  assert.equal(result.error,"svara_unsafe_plan");assert.equal(calls,1);
 }
});
test("Svara refuses 401, 402, 429 and malformed audio, with no autonomous retry",async()=>{
 for(const status of [401,402,429,200]){
  const env={DB:database(),SVARA_API_KEY:"fake",AION_SVARA_ZERO_SPEND:"confirmed"};let calls=0;
  const fetcher=async url=>{calls++;return url.endsWith("/usage")?Response.json(svaraUsage()):new Response("bad",{status})};
  const result=await runStudioMediaDiagnostic(env,{clock,fetcher});assert.equal(result.error,status===200?"svara_invalid_audio":"svara_http_"+status);
  assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now+60000,fetcher})).state,"no_due_media");assert.equal(calls,2);
 }
});

test("Sogni account checks only balance and subscription without exposing financial amounts or enabling generation",async()=>{
 const DB=database(),env={DB,SOGNI_API_KEY:"fake-key"},calls=[];
 const fetcher=async(url,o)=>{calls.push(url);assert.equal(o.method,"GET");assert.equal(o.headers.Authorization,"Bearer fake-key");assert.equal(o.redirect,"error");
  if(url.endsWith("/balance"))return Response.json({status:"success",data:{spark:{net:"83.371",premiumCredit:"0"},sogni:{net:"0"}}});
  assert.equal(url,"https://api.sogni.ai/v1/subscriptions/status");return Response.json({data:{subscription:{active:false,status:"none"}}})
 };
 const result=await runStudioMediaDiagnostic(env,{fetcher,clock});assert.equal(result.state,"account_checked");assert.equal(result.error,"sogni_free_eligibility_unverified");assert.equal(calls.length,2);
 const row=(await mediaSnapshot(DB)).find(x=>x.id==="sogni_account");assert.equal(row.production,false);assert.equal(row.state,"account_checked");assert.ok(!JSON.stringify(row).includes("83.371"));
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+60000})).state,"no_due_media");assert.equal(calls.length,2);
 await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+86400001});assert.equal(calls.length,4);
});
test("Vercel balance does not prove free credit origin and cannot activate model inference",async()=>{
 const env={DB:database(),AI_GATEWAY_API_KEY:"fake-gateway"};let calls=0;
 const fetcher=async(url,o)=>{calls++;assert.equal(url,"https://ai-gateway.vercel.sh/v1/credits");assert.equal(o.method,"GET");assert.equal(o.headers.Authorization,"Bearer fake-gateway");return Response.json({balance:"4.50",total_used:"0.50",token_pass:null})};
 const result=await runStudioMediaDiagnostic(env,{clock,fetcher});assert.equal(result.error,"vercel_free_credit_origin_unverified");assert.equal(result.state,"account_checked");assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="vercel_account").production,false);assert.equal(calls,1);
});
test("read-only account probes fail closed on HTTP errors, paid assets and active plans",async()=>{
 for(const status of [401,402,429,200]){
  const env={DB:database(),AI_GATEWAY_API_KEY:"fake"};let calls=0;
  const result=await runStudioMediaDiagnostic(env,{clock,fetcher:async()=>{calls++;return new Response("private response",{status})}});
  assert.equal(result.state,"failed");assert.equal(result.error,status===200?"account_invalid_response":"account_http_"+status);assert.equal(calls,1);assert.ok(!JSON.stringify(result).includes("private response"));
 }
 for(const [premium,active,expected] of [["5",false,"sogni_paid_asset_balance"],["0",true,"sogni_subscription_or_trial"]]){
  const env={DB:database(),SOGNI_API_KEY:"fake"};const result=await runStudioMediaDiagnostic(env,{clock,fetcher:async url=>url.endsWith("/balance")?Response.json({status:"success",data:{spark:{net:"10",premiumCredit:premium},sogni:{net:"0"}}}):Response.json({data:{subscription:{active,status:active?"trialing":"none"}}})});
  assert.equal(result.error,expected);assert.equal(result.state,"account_checked");
 }
});

test("Svara account preflight is opt-in, read-only and never verifies production",async()=>{
 const env={DB:database(),SVARA_API_KEY:"fake",AION_SVARA_ACCOUNT_PREFLIGHT:"true"};let calls=0;
 const result=await runStudioMediaDiagnostic(env,{clock,fetcher:async(url,o)=>{calls++;assert.ok(url.endsWith("/usage"));assert.equal(o.method,"GET");return Response.json(svaraUsage())}});
 assert.equal(result.state,"account_checked");assert.equal(result.error,"svara_free_lots_observed");assert.equal(calls,1);
 const rows=await mediaSnapshot(env.DB);assert.equal(rows.find(c=>c.id==="svara_account").production,false);assert.equal(rows.find(c=>c.id==="svara_tts").state,"untested");
 await assert.rejects(svaraSpeech(env,"hello","en"),/not_confirmed/);
});


test("Kling trial account checks are read-only and do not authorize generation",async()=>{
 for(const [provider,key,url,payload] of [
 ["kie","KIE_API_KEY","https://api.kie.ai/api/v1/chat/credit",{code:200,data:80}],
 ["wavespeed","WAVESPEED_API_KEY","https://api.wavespeed.ai/api/v3/balance",{code:200,data:{balance:1}}],
 ["piapi","PIAPI_API_KEY","https://api.piapi.ai/account/info",{data:{equivalent_in_usd:"0.50"}}]]){
  const env={DB:database(),[key]:"fake-key"};let calls=0;
  const r=await runStudioMediaDiagnostic(env,{clock,fetcher:async(u,o)=>{calls++;assert.equal(o.method,"GET");assert.equal(u,url);assert.equal(o.redirect,"error");return Response.json(payload)}});
  assert.equal(r.state,"account_checked");assert.equal(r.error,provider+"_trial_credit_origin_unverified");assert.equal(calls,1);
  assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id===provider+"_account").production,false);
 }
});
test("encoded account error cannot be mistaken for free credits",async()=>{
 const env={DB:database(),KIE_API_KEY:"fake-key"};
 const r=await runStudioMediaDiagnostic(env,{clock,fetcher:async()=>Response.json({code:401,data:80})});
 assert.equal(r.state,"failed");assert.equal(r.error,"account_http_401");
});

test("Novita and Replicate credentials are checked without generation or leaking billing/account details",async()=>{
 const DB=database(),env={DB,NOVITA_API_KEY:"fake-novita",REPLICATE_API_TOKEN:"fake-replicate"},calls=[];
 const fetcher=async(url,o)=>{calls.push(url);assert.equal(o.method,"GET");assert.equal(o.redirect,"error");
  if(url==="https://api.novita.ai/openapi/v1/billing/balance/detail"){assert.equal(o.headers.Authorization,"Bearer fake-novita");return Response.json({availableBalance:"17777",cashBalance:"0",creditLimit:"0",pendingCharges:"0",outstandingInvoices:"0"})}
  assert.equal(url,"https://api.replicate.com/v1/account");assert.equal(o.headers.Authorization,"Bearer fake-replicate");return Response.json({type:"user",username:"private-account",name:"Private Name"});
 };
 for(const [id,error] of [["novita_account","novita_free_credit_origin_unverified"],["replicate_account","replicate_authenticated_quota_unverified"]]){
  const r=await runStudioMediaDiagnostic(env,{clock,fetcher});assert.deepEqual(r,{id,state:"account_checked",error});
 }
 const rows=await mediaSnapshot(DB);for(const id of ["novita_account","replicate_account"])assert.equal(rows.find(c=>c.id===id).production,false);
 assert.doesNotMatch(JSON.stringify(rows),/17777|private-account|Private Name|fake-novita|fake-replicate/);
 assert.equal((await runStudioMediaDiagnostic(env,{clock,fetcher})).state,"no_due_media");assert.equal(calls.length,2);
});
test("Novita refuses ambiguous balance, debt, credit line, purchased balance and empty credits",async()=>{
 const base={availableBalance:"100",cashBalance:"0",creditLimit:"0",pendingCharges:"0",outstandingInvoices:"0"};
 for(const [change,error,state] of [[{creditLimit:"1"},"novita_credit_line_present","account_checked"],[{cashBalance:"1"},"novita_topup_balance_present","account_checked"],[{outstandingInvoices:"1"},"novita_billing_activity","account_checked"],[{availableBalance:"-1"},"novita_billing_activity","account_checked"],[{availableBalance:"0"},"novita_no_credit","account_checked"],[{pendingCharges:null},"account_invalid_response","failed"]]){
  const r=await runStudioMediaDiagnostic({DB:database(),NOVITA_API_KEY:"fake"},{clock,fetcher:async()=>Response.json({...base,...change})});assert.equal(r.error,error);assert.equal(r.state,state);
 }
 const r=await runStudioMediaDiagnostic({DB:database(),REPLICATE_API_TOKEN:"fake"},{clock,fetcher:async()=>Response.json({error:"private"})});assert.equal(r.error,"account_invalid_response");assert.equal(r.state,"failed");
});

test("Agnes performs a real isolated four-second diagnostic even with no project, and records the returned MP4",async()=>{
 const {FREE_READ,AGNES_API,serveFrame}=await import("../src/agnes.mjs"),t=FREE_READ-86400000,DB=database(),env={DB,AGNES_API_KEY:"fake-key"};
 let posts=0,polls=0,downloads=0;
 const movie=new Uint8Array(6000);movie.set(new TextEncoder().encode("ftyp"),4);
 const fetcher=async(url,o)=>{
  if(url===AGNES_API+"/v1/videos"){posts++;const b=JSON.parse(o.body);assert.equal(b.model,"agnes-video-2.5-flash");assert.equal(b.seconds,"4");assert.equal(b.n,1);
   const img=await serveFrame({env,request:new Request(b.first_frame)},t);assert.equal(img.status,200);assert.equal(new Uint8Array(await img.arrayBuffer())[0],255);return Response.json({video_id:"video_1"})}
  if(url.startsWith(AGNES_API)){polls++;return Response.json({status:"completed",url:"https://cdn.example/film.mp4"})}
  downloads++;assert.equal(o.headers?.Authorization,undefined);return new Response(movie);
 };
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t,fetcher})).state,"pending");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+1000,fetcher})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+60000,fetcher})).state,"verified");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+120000,fetcher})).state,"no_due_media");
 assert.deepEqual([posts,polls,downloads],[1,1,1]);
 assert.equal((await mediaSnapshot(DB)).find(x=>x.id==="agnes_video").state,"verified");
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM sqlite_master WHERE name='studio_clip_jobs'").get().n,0);
});
test("Agnes diagnostic obeys expiry, retries only explicit rate refusal and never replays an uncertain submit",async()=>{
 const {FREE_READ}=await import("../src/agnes.mjs"),env={DB:database(),AGNES_API_KEY:"fake"},t=FREE_READ-86400000;
 let calls=0;const fetcher=async()=>{calls++;if(calls===1)return new Response("",{status:429});throw new TypeError("network")};
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t,fetcher})).error,"agnes_429");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+299999,fetcher})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+300000,fetcher})).error,"agnes_submission_uncertain");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+600000,fetcher})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic({...env,DB:database()},{clock:()=>FREE_READ,fetcher})).state,"no_due_media");
 assert.equal(calls,2);
});

test("Svara free lots route checks current grants before synthesis and honors explicit denial",async()=>{
 for(const denied of [true,false]){
 const env={DB:database(),SVARA_API_KEY:"fake",AION_SVARA_FREE_LOTS_ONLY:"true",...(denied?{AION_SVARA_ZERO_SPEND:"no"}:{})};
 let calls=0;
 const r=await runStudioMediaDiagnostic(env,{clock,fetcher:async url=>{calls++;return url.endsWith("/usage")?Response.json(svaraUsage()):new Response(svaraWav())}});
 assert.equal(r.state,denied?"disabled":"verified");assert.equal(calls,denied?0:2);
 }
});

test("PixelSter is independent of Horde, requires media evidence, and has an isolated fair-use budget",async()=>{
 const env={DB:database(),AION_PIXELSTER_ENABLED:"true",AION_HORDE_ENABLED:"false"};let submits=0;
 const fetcher=async(url,o)=>{
  assert.equal(o.redirect,"error");assert.equal(o.headers?.Authorization,undefined);
  if(url==="https://freeapi.pro/api/tti"){submits++;assert.equal(JSON.parse(o.body).ratio,"9:16");return Response.json({success:true,imageUrl:"https://cdn.freeapi.pro/test.png"})}
  assert.equal(url,"https://cdn.freeapi.pro/test.png");return new Response(Uint8Array.from(atob(png.split(",")[1]),c=>c.charCodeAt(0)));
 };
 assert.equal(await drawPixelster(env,"original illustration",{fetcher,clock}),null);
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 assert.equal((await mediaSnapshot(env.DB,env)).find(c=>c.id==="pixelster_image").state,"verified");
 assert.equal(await drawPixelster(env,"original illustration",{fetcher,clock}),null);
 for(let i=1;i<6;i++)assert.ok(await drawPixelster(env,"original illustration",{fetcher,clock:()=>now+i*120000}));
 assert.equal(await drawPixelster(env,"original illustration",{fetcher,clock:()=>now+12*60000}),null);
 assert.equal(submits,6);
});
test("PixelSter independently pauses on rate refusal and rejects untrusted assets",async()=>{
 const env={DB:database(),AION_PIXELSTER_ENABLED:"true"};let calls=0;
 const unsafe=async()=>{calls++;return Response.json({success:true,imageUrl:"https://example.test/asset.png"})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher:unsafe,clock})).error,"unsafe_asset_url");
 assert.equal(calls,1);
 const later=now+7200000;
 const result=await runStudioMediaDiagnostic(env,{clock:()=>later,fetcher:async()=>new Response("",{status:429,headers:{"Retry-After":"10800"}})});
 assert.equal(result.error,"HTTP 429");assert.equal(env.DB.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='pixelster'").get().until_at,later+10800000);
 assert.equal(env.DB.sql.prepare("SELECT count(*) AS n FROM studio_provider_cooldowns WHERE provider='horde'").get().n,0);
});

test("Talos vision retries explicit server failures after two hours, never before its circuit",async()=>{
 const env=await setup("talos");let calls=0;
 const fetcher=async()=>{calls++;return calls===1?new Response("",{status:502}):Response.json({choices:[{message:{content:'{"color":"red"}'}}]})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).error,"HTTP 502");
 env.DB.sql.prepare("UPDATE ai_provider_backoff SET cooldown_until=? WHERE provider='talos'").run(now+3*3600000);
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+119*60000})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+2*3600000})).state,"no_due_media");
 assert.equal(calls,1);
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock:()=>now+3*3600000+1000})).state,"verified");
 assert.equal(calls,2);
});

test("Tripo checks the separate API wallet once daily and never activates generation",async()=>{
 const env={DB:database(),TRIPO_API_KEY:"fixture-secret"};let calls=0;
 const fetcher=async(url,o)=>{calls++;assert.equal(url,"https://openapi.tripo3d.ai/v3/account/balance");assert.equal(o.method,"GET");assert.equal(o.headers.Authorization,"Bearer fixture-secret");assert.equal(o.redirect,"error");return Response.json({code:0,data:{currency:"USD",balance:1234,frozen:0,balance_amount:"12.34",frozen_amount:"0.00"}})};
 const r=await runStudioMediaDiagnostic(env,{clock,fetcher});
 assert.deepEqual(r,{id:"tripo_account",state:"account_checked",error:"tripo_api_credit_origin_unverified"});
 const row=(await mediaSnapshot(env.DB,env)).find(c=>c.id==="tripo_account");
 assert.equal(row.production,false);assert.equal(row.state,"account_checked");assert.doesNotMatch(JSON.stringify(row),/1234|12\.34|fixture-secret/);
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now+60000,fetcher})).state,"no_due_media");assert.equal(calls,1);
});
test("Tripo refuses missing, inconsistent, error and empty balance as production evidence",async()=>{
 const base={currency:"USD",balance:0,frozen:0,balance_amount:"0.00",frozen_amount:"0.00"};
 for(const [payload,state,error] of [
 [{code:0,data:base},"account_checked","tripo_api_no_credit"],
 [{code:0,data:{...base,frozen:100,frozen_amount:"1.00"}},"account_checked","tripo_frozen_credit_origin_unverified"],
 [{code:0,data:{...base,balance:100}},"failed","account_invalid_response"],
 [{code:401,data:base},"failed","account_invalid_response"],
 [{code:0,data:{...base,balance:null}},"failed","account_invalid_response"]]){
 const env={DB:database(),TRIPO_API_KEY:"fixture"};
 const r=await runStudioMediaDiagnostic(env,{clock,fetcher:async()=>Response.json(payload)});
 assert.equal(r.state,state);assert.equal(r.error,error);
 assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="tripo_account").production,false);
 }
});

test("Agnes recovers a legacy task-less 503 once after a day, but never replays a new ambiguous 503",async()=>{
 const {FREE_READ,AGNES_MODEL}=await import("../src/agnes.mjs"),DB=database(),env={DB,AGNES_API_KEY:"fake"},t=FREE_READ-3*86400000;
 await runStudioMediaDiagnostic(env,{clock:()=>t,fetcher:async()=>new Response("",{status:503})});
 assert.equal(DB.sql.prepare("SELECT error FROM studio_media_checks WHERE capability='agnes_video'").get().error,"agnes_submission_uncertain");
 DB.sql.prepare("UPDATE studio_media_checks SET error='agnes_503' WHERE capability='agnes_video'").run();
 let calls=0;const fetcher=async()=>{calls++;return new Response("",{status:503})};
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+86399999,fetcher})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+86400000,fetcher})).error,"agnes_submission_uncertain");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+2*86400000,fetcher})).state,"no_due_media");
 assert.equal(calls,1);
});
test("Agnes retries an explicit full queue only after the service's retry window",async()=>{
 const {FREE_READ}=await import("../src/agnes.mjs"),DB=database(),env={DB,AGNES_API_KEY:"fake"},t=FREE_READ-86400000;
 let calls=0;const fetcher=async()=>{calls++;return calls===1?Response.json({code:"video_queue_full"},{status:503,headers:{"Retry-After":"900"}}):Response.json({video_id:"video_2"})};
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t,fetcher})).error,"agnes_queue_full");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+300000,fetcher})).state,"no_due_media");
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+900000,fetcher})).state,"pending");
 assert.equal(calls,2);
});

test("PixelSter reports the local allowance separately and skips exhausted diagnostics for other capabilities",async()=>{
 const {pixelsterAvailability}=await import("../src/studio-media-providers.mjs");
 const DB=database(),env={DB,AION_PIXELSTER_ENABLED:"true",AGNES_API_KEY:"fake-key"};
 const {FREE_READ}=await import("../src/agnes.mjs"),now=FREE_READ-86400000,clock=()=>now;
 await DB.prepare("CREATE TABLE studio_pixelster_budget(day TEXT PRIMARY KEY,used INTEGER NOT NULL,last_at INTEGER NOT NULL)").run();
 await DB.prepare("INSERT INTO studio_pixelster_budget VALUES(?,?,?)").bind(new Date(now).toISOString().slice(0,10),6,now-120000).run();
 const a=await pixelsterAvailability(DB,now);assert.equal(a.reason,"daily_budget");assert.equal(a.remaining,0);assert.equal(a.limit,6);
 const snapshot=(await mediaSnapshot(DB,env,now)).find(x=>x.id==="pixelster_image");assert.equal(snapshot.availability.reason,"daily_budget");
 let calls=[];const r=await runStudioMediaDiagnostic(env,{clock,fetcher:async url=>{calls.push(url);return new Response("",{status:429})}});assert.equal(r.id,"agnes_video");assert.equal(calls.length,1);assert.match(calls[0],/agnes-ai/);
 assert.equal((await pixelsterAvailability(DB,a.resetAt)).remaining,6);
});
test("PixelSter distinguishes the two-minute local interval from the provider's longer cooldown",async()=>{
 const {pixelsterAvailability}=await import("../src/studio-media-providers.mjs");
 const DB=database();await DB.prepare("CREATE TABLE studio_pixelster_budget(day TEXT PRIMARY KEY,used INTEGER NOT NULL,last_at INTEGER NOT NULL)").run();
 await DB.prepare("INSERT INTO studio_pixelster_budget VALUES(?,?,?)").bind(new Date(now).toISOString().slice(0,10),1,now).run();
 assert.equal((await pixelsterAvailability(DB,now)).reason,"local_interval");
 await DB.prepare("CREATE TABLE studio_provider_cooldowns(provider TEXT PRIMARY KEY,until_at INTEGER NOT NULL)").run();
 await DB.prepare("INSERT INTO studio_provider_cooldowns VALUES('pixelster',?)").bind(now+3600000).run();
 const a=await pixelsterAvailability(DB,now);assert.equal(a.reason,"provider_cooldown");assert.equal(a.nextAt,now+3600000);assert.equal(a.remaining,5);
});

test("Sogni pending diagnostics do not starve an untested alternative image engine",async()=>{
 const env=await setup("freeai");env.AION_SOGNI_FREE_ONLY="true";env.SOGNI_API_KEY="fake";
 const {SOGNI_MODEL}=await import("../src/sogni-image.mjs");
 await env.DB.prepare("CREATE TABLE IF NOT EXISTS studio_media_checks (capability TEXT PRIMARY KEY, model TEXT NOT NULL, state TEXT NOT NULL, updated_at INTEGER NOT NULL, task TEXT, polls INTEGER NOT NULL DEFAULT 0, started_at INTEGER NOT NULL, error TEXT)").run();
 await env.DB.prepare("INSERT INTO studio_media_checks(capability,model,state,updated_at,task,started_at) VALUES(?,?,'pending',?,?,?)").bind("sogni_image",SOGNI_MODEL,now,"diag-existing",now).run();
 let calls=0;
 const r=await runStudioMediaDiagnostic(env,{clock:()=>now+1000,imageOnly:true,imageEligible:["sogni_image","freeai_image"],fetcher:async url=>{calls++;assert.match(url,/api\.free\.ai/);return Response.json({image_url:png})}});
 assert.equal(r.id,"freeai_image");assert.equal(r.state,"verified");assert.equal(calls,1);
 assert.equal(env.DB.sql.prepare("SELECT task FROM studio_media_checks WHERE capability='sogni_image'").get().task,"diag-existing");
});

test("Agnes explicit queue refusal recovers indefinitely every complete minute without duplicate ambiguous submissions",async()=>{
 const {FREE_READ}=await import("../src/agnes.mjs"),env={DB:database(),AGNES_API_KEY:"fake"},t=FREE_READ-86400000;let calls=0;
 const fetcher=async()=>{calls++;return calls<=4?Response.json({code:"video_queue_full"},{status:503}):Response.json({video_id:"video_2"})};
 for(let i=0;i<4;i++){assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+i*60000,fetcher})).error,"agnes_queue_full");assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+i*60000+59999,fetcher})).state,"no_due_media")}
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>t+240000,fetcher})).state,"pending");assert.equal(calls,5);
});

test("Sogni diagnostic recovers a transient account read using the same durable job",async()=>{
 const DB=database(),env={DB,SOGNI_API_KEY:"fake",AION_SOGNI_FREE_ONLY:"true"},t=Date.UTC(2026,11,30);let calls=0,posts=0;
 const fetcher=async(url,o)=>{calls++;if(url.endsWith("/balance"))return calls===1?new Response("unavailable",{status:503}):Response.json({status:"success",data:{spark:{net:"400",premiumCredit:"0"},sogni:{net:"0"}}});if(url.endsWith("/subscriptions/status"))return Response.json({data:{subscription:{active:false,status:"none"}}});posts++;return Response.json({data:{workflow:{workflowId:"wf_recovered",status:"queued"}}},{status:201})};
 const run=now=>runStudioMediaDiagnostic(env,{clock:()=>now,fetcher,imageOnly:true,imageEligible:["sogni_image"]});
 assert.equal((await run(t)).error,"sogni_preflight_transient");const task=DB.sql.prepare("SELECT task FROM studio_media_checks WHERE capability='sogni_image'").get().task;
 assert.equal((await run(t+59999)).state,"no_due_media");assert.equal(calls,1);
 assert.equal((await run(t+60000)).state,"pending");assert.equal(posts,1);assert.equal(DB.sql.prepare("SELECT task FROM studio_media_checks WHERE capability='sogni_image'").get().task,task);
});

test("Free.ai reserves text and image tokens together and leaves unverified external models unused",async()=>{
 const env=await setup("freeai");
 assert.equal(scoutProviders.freeai.model,"qwen7b");assert.equal(scoutProviders.freeai.url,"https://api.free.ai/v1/chat/");
 assert.equal(await reserveProvider(env,"freeai",now,{tokenReserve:10000}),true);
 assert.equal(await reserveProvider(env,"freeai",now+60000,{tokenReserve:10000}),true);
 for(let i=2;i<9;i++)assert.equal(await reserveProvider(env,"freeai",now+i*60000,{drawing:true}),true);
 assert.equal(await reserveProvider(env,"freeai",now+9*60000,{drawing:true}),false);
 assert.equal(env.DB.sql.prepare("SELECT used FROM ai_freeai_token_reservations").get().used,27000);
});

test("Free.ai text explicitly uses the documented self-hosted model and measures supplier usage",async()=>{
 const {configuredScoutProviders}=await import("../manager/scout-providers.mjs"),env=await setup("freeai");let measured;
 const p=configuredScoutProviders(env,async(url,o)=>{assert.equal(url,"https://api.free.ai/v1/chat/");assert.equal(JSON.parse(o.body).model,"qwen7b");return Response.json({choices:[{message:{content:"ok"}}],free_ai_usage:{source:"self_hosted",tokens_charged:120,tokens_used:130}})})[0];
 assert.equal(await p.complete({role:"Test",input:"Test",measure:u=>measured=u}),"ok");assert.equal(measured.total_tokens,130);
 const wrong=configuredScoutProviders(env,async()=>Response.json({choices:[{message:{content:"external"}}],free_ai_usage:{source:"external",tokens_charged:100}}))[0];
 await assert.rejects(wrong.complete({role:"Test",input:"Test"}),/freeai_unverified_source/);
});

test("Svara retries read-only preflight on its own cycle and honors Retry-After without synthesis replay",async()=>{
 const env={DB:database(),SVARA_API_KEY:"fake",AION_SVARA_ZERO_SPEND:"confirmed"};let reads=0,submits=0;
 const fetcher=async url=>{
  if(url.endsWith("/usage")){reads++;return reads===1?new Response("busy",{status:503,headers:{"Retry-After":"120"}}):Response.json(svaraUsage())}
  submits++;return new Response(svaraWav());
 };
 assert.equal((await runStudioMediaDiagnostic(env,{clock,fetcher})).error,"svara_preflight_transient");
 assert.equal(submits,0);
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now+60000,fetcher})).error,"svara_quota_or_rate");
 assert.equal(reads,1);
 assert.equal((await runStudioMediaDiagnostic(env,{clock:()=>now+120000,fetcher})).state,"verified");
 assert.equal(reads,2);assert.equal(submits,1);
});

test("media diagnostics and verified media are independent of failed text diagnostics, but retain shared quota and cooldown",async()=>{
 const env=await setup("freeai");let calls=0;
 env.DB.sql.prepare("UPDATE ai_provider_diagnostics SET status='failed' WHERE provider='freeai'").run();
 env.DB.sql.prepare("UPDATE ai_infrastructure SET status='diagnostic_failed' WHERE provider='freeai'").run();
 const fetcher=async()=>{calls++;return Response.json({image_url:png})};
 assert.equal(await reserveProvider(env,"freeai",now),false,"ordinary text still needs its own verification");
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 assert.ok(await drawFreeAI(env,"public original illustration",{fetcher,clock:()=>now+60000}));
 env.DB.sql.prepare("INSERT INTO ai_provider_backoff VALUES('freeai',?,'rate_limit')").run(now+3600000);
 assert.equal(await drawFreeAI(env,"public original illustration",{fetcher,clock:()=>now+120000}),null);
 assert.equal(calls,2);
});
test("Talos visual verification is independent of its text model",async()=>{
 const env=await setup("talos");let calls=0;
 env.DB.sql.prepare("DELETE FROM ai_provider_diagnostics WHERE provider='talos'").run();
 const fetcher=async()=>{calls++;return Response.json({choices:[{message:{content:'{"color":"red"}'}}]})};
 assert.equal((await runStudioMediaDiagnostic(env,{fetcher,clock})).state,"verified");
 assert.ok(await talosEyes(env,{role:"Review",input:[{type:"text",text:"Look"},{type:"image_url",image_url:{url:png}}]},JSON.parse,{fetcher,clock:()=>now+60000}));
 assert.equal(await reserveProvider(env,"talos",now+120000),false);
 assert.equal(calls,2);
});

test("a pending drawing can request only the visual diagnostic without using image or video quota",async()=>{
 const env=await setup("talos");
 env.AION_PIXELSTER_ENABLED="true";
 let calls=0;
 const fetcher=async url=>{
  calls++;assert.equal(url,scoutProviders.talos.url);
  return Response.json({choices:[{message:{content:'{"color":"red"}'}}]});
 };
 const r=await runStudioMediaDiagnostic(env,{fetcher,clock,onlyCapabilities:["talos_vision"]});
 assert.equal(r.id,"talos_vision");assert.equal(r.state,"verified");
 assert.equal(calls,1);
 assert.equal((await mediaSnapshot(env.DB)).find(c=>c.id==="pixelster_image").state,"untested");
});
