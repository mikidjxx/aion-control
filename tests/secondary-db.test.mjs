import test from "node:test";
import assert from "node:assert/strict";
import {cachedProjection,secondaryStatus} from "../src/secondary-db.mjs";
const env={AION_TURSO_ZERO_SPEND:"confirmed",TURSO_URL:"libsql://aion-cache.example.turso.io",TURSO_AUTH_TOKEN:"test-only"};
const ok=result=>({type:"ok",response:{type:"execute",result}});
const row=(value,at)=>[{type:"text",value:JSON.stringify(value)},{type:"integer",value:String(at)}];
const response=(...results)=>Response.json({results:[...results,{type:"ok",response:{type:"close"}}]});
test("no secrets, no external traffic, D1 works",async()=>{
 let calls=0;
 const r=await cachedProjection({},"growth-v1",async()=>({ok:true}),{fetcher:async()=>{calls++;throw Error()}});
 assert.equal(calls,0); assert.deepEqual(r,{value:{ok:true},source:"d1",stale:false});
});
test("credential never leaves approved Turso HTTPS host",async()=>{
 let calls=0;
 const r=await cachedProjection({...env,TURSO_URL:"https://evil.example/"},"growth-v1",async()=>1,{fetcher:async()=>{calls++}});
 assert.equal(r.source,"d1"); assert.equal(calls,0);
});
test("fresh remote projection avoids D1 entirely",async()=>{
 const fetcher=async(url,init)=>{
  assert.equal(url,"https://aion-cache.example.turso.io/v2/pipeline");
  assert.equal(init.redirect,"error");
  assert.equal(init.headers.Authorization,"Bearer test-only");
  const q=JSON.parse(init.body).requests[0];
  assert.match(q.stmt.sql,/^SELECT/);
  assert.equal(q.stmt.args[0].value,"growth-v1");
  return response(ok({rows:[row({series:[1]},1000)]}));
 };
 const r=await cachedProjection(env,"growth-v1",()=>{throw Error("D1 must not be read")},{now:2000,fetcher});
 assert.deepEqual(r,{value:{series:[1]},source:"turso",stale:false});
});
test("cache miss loads D1 and persists bound JSON safely",async()=>{
 let calls=0;
 const fetcher=async(url,init)=>{
  calls++;
  const q=JSON.parse(init.body).requests;
  if(calls===1)return response(ok({rows:[]}));
  assert.match(q[0].stmt.sql,/CREATE TABLE IF NOT EXISTS/);
  assert.match(q[1].stmt.sql,/INSERT INTO/);
  assert.equal(q[1].stmt.args[1].value,JSON.stringify({learned:"don't interpolate"}));
  return response(ok({rows:[]}),ok({rows:[]}));
 };
 const r=await cachedProjection(env,"shared-learning-v1",async()=>({learned:"don't interpolate"}),{now:1000,fetcher});
 assert.equal(calls,2); assert.equal(r.source,"d1");
});
test("stale remote cache survives exhausted D1 within explicit bound",async()=>{
 const fetcher=async()=>response(ok({rows:[row({count:9},1000)]}));
 const loader=()=>{throw Error("D1 quota");};
 const r=await cachedProjection(env,"growth-v1",loader,{ttlMs:100,staleMs:2000,now:1500,fetcher});
 assert.equal(r.stale,true); assert.equal(r.value.count,9);
 await assert.rejects(cachedProjection(env,"growth-v1",loader,{ttlMs:100,staleMs:2000,now:4000,fetcher}),/D1 quota/);
});
test("remote outage leaves D1 working without repeated remote write",async()=>{
 let calls=0;
 const r=await cachedProjection(env,"growth-v1",async()=>42,{fetcher:async()=>{calls++;return new Response("",{status:429})}});
 assert.equal(r.value,42);assert.equal(r.source,"d1");assert.equal(calls,1);
});
test("diagnostic reflects reachability, disabled state, and failed auth",async()=>{
 assert.equal((await secondaryStatus({})).status,"not_configured");
 assert.equal((await secondaryStatus(env,async()=>response(ok({rows:[[{type:"integer",value:"1"}]]})))).status,"reachable");
 assert.equal((await secondaryStatus(env,async()=>new Response("",{status:401}))).status,"unreachable");
});
test("only fixed non-authoritative projections are eligible",async()=>{
 await assert.rejects(cachedProjection(env,"payments",async()=>1),/projection_not_allowed/);
});
