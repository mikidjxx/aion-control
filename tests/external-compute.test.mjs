import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {probeSaturn,probeModelScope,computeDiagnosticRequest,computeConfiguration} from "../src/external-compute.mjs";
const now=Date.UTC(2026,11,27,12),secret="test-token";
const env=()=>({DB:database(),AION_VIEW_TOKEN:"view",SATURN_TOKEN:secret,AION_CLOUDFLARE_PLAN:"paid"});
const call=(provider,method="POST",token="view")=>new Request("https://aion.test/api/compute/"+provider,{method,headers:{Authorization:"Bearer "+token}});
test("Saturn: only two fixed GETs, bearer key never returned, quotas not certified",async()=>{
 const seen=[];
 const fetcher=async(url,o)=>{seen.push(url);assert.equal(o.method,"GET");assert.equal(o.redirect,"error");assert.equal(o.headers.Authorization,"Bearer "+secret);
 return Response.json(seen.length===1?{id:"private-id",username:"private",active:true}:{hours_per_day:4,hours_per_month:20,hours_forever:null,secret:"private"});
 };
 const r=await probeSaturn(env(),{fetcher,now});
 assert.equal(r.status,"authenticated");assert.deepEqual(r.reported,{hoursDay:4,hoursMonth:20,hoursForever:null});
 assert.equal(r.executionEnabled,false);assert.equal(r.billingVerified,false);assert.doesNotMatch(JSON.stringify(r),/private|test-token/);
 assert.equal(seen[0],"https://app.community.saturnenterprise.io/api/user");assert.match(seen[1],/^https:\/\/app\.community\.saturnenterprise\.io\/api\/user\/usage\/aggregated\?/);
});
test("Saturn: 204/401 and bad responses fail closed",async()=>{
 for(const r of [new Response(null,{status:204}),new Response(null,{status:401}),Response.json({})]){
  const result=await probeSaturn(env(),{fetcher:async()=>r});assert.equal(result.status,"failed")
 }
 assert.equal((await probeSaturn({},{fetcher:()=>assert.fail()})).status,"missing_token");
});
test("ModelScope: fixed public GPU diagnostic; CPU-only never marks GPU ready",async()=>{
 let n=0;
 const r=await probeModelScope(env(),{fetcher:async(url,o)=>{
  assert.ok(url.startsWith("https://aionstudio-aionstudio.ms.show/gradio_api/call/gpu_check"));assert.equal(o.headers.Authorization,undefined);assert.equal(o.redirect,"error");
  if(++n===1){assert.equal(o.method,"POST");assert.equal(o.body,'{"data":[]}');return Response.json({event_id:"abcd1234"})}
  assert.equal(o.method,"GET");assert.ok(url.endsWith("/abcd1234"));
  return new Response("event: complete\ndata: "+JSON.stringify(["AIONSTUDIO | Runtime diagnostic\nCUDA is not available in this request. Check xGPU eligibility and resource settings."])+"\n\n")
 }});
 assert.equal(n,2);assert.equal(r.status,"cpu_only");assert.equal(r.executionEnabled,false);
});
test("ModelScope rejects unsafe event IDs and non-diagnostic answers",async()=>{
 let n=0;assert.equal((await probeModelScope(env(),{fetcher:async()=>{n++;return Response.json({event_id:"../../evil"})}})).status,"failed");assert.equal(n,1);
});
test("Manual route authentication, method, pause and hourly reservation",async()=>{
 const e=env();let n=0;
 const fetcher=async()=>{n++;return Response.json(n%2?{id:"x"}:{hours_per_day:1})};
 const go=(req,opts={})=>computeDiagnosticRequest({env:e,request:req},{now,fetcher,...opts});
 assert.equal((await go(call("saturn","POST","bad"))).status,401);
 assert.equal((await go(call("saturn","GET"))).status,405);
 e.AION_PAUSED="true";assert.equal((await go(call("saturn"))).status,503);delete e.AION_PAUSED;assert.equal(n,0);
 const a=await Promise.all([go(call("saturn")),go(call("saturn"))]);assert.equal(n,2);
 const r=await (await go(call("saturn"))).json();assert.equal(r.cached,true);assert.equal(r.status,"authenticated");assert.equal(n,2);
 assert.equal(computeConfiguration(e).saturn.executionEnabled,false);
 assert.equal(a.length,2);
});
