import test from "node:test";
import assert from "node:assert/strict";
import {cloudProvider} from "../manager/cloud-providers.mjs";

const call=(status,body)=>cloudProvider({vendor:"requesty",model:"nvidia/nemotron-3-ultra-550b-a55b",key:"k",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
 fetchImpl:async()=>new Response(body,{status})}).complete({role:"r",input:"i"}).then(()=>assert.fail("must refuse"),e=>e);
const router=message=>JSON.stringify({error:{origin:"router",message}});

test("a refused call says why in a fixed word, never in the engine's own text",async()=>{
 for(const [message,detail] of [
  ["Invalid authorization token","invalid_key"],
  ["Your account has been restricted","account_restricted"],
  ["Requests from this IP address are not allowed for your organization","ip_not_allowed"],
  ["Provider blocked by policy","model_blocked"],
  ["secret sk-123","unknown_refusal"]
 ]){
  const e=await call(403,router(message));
  assert.equal(e.message,"Provider unavailable: 403");
  assert.equal(e.detail,detail);
 }
 assert.equal((await call(429,router("Invalid api key"))).detail,null);
});
test("Requesty never sends a second request without a new quota reservation",async()=>{
 const tried=[],ask=replies=>cloudProvider({vendor:"requesty",model:"nvidia/nemotron-3-ultra-550b-a55b",key:"k",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
  fetchImpl:async(url,o)=>{tried.push(JSON.parse(o.body).model);const s=replies.shift();return s===200?Response.json({choices:[{message:{content:"ok"}}]}):new Response(router("Provider and/or model not supported"),{status:s});}}).complete({role:"r",input:"i"});
 await assert.rejects(ask([404,200]),e=>e.detail==="model_not_listed");
 assert.deepEqual(tried,["nvidia/nemotron-3-ultra-550b-a55b"]);
 await assert.rejects(ask([429]),/429/);assert.equal(tried.length,2);
 assert.equal(await ask([200]),"ok");assert.equal(tried.length,3);
 const paid=cloudProvider({vendor:"requesty",model:"paid-model",key:"k",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1});assert.equal(paid.enabled,false);
});
