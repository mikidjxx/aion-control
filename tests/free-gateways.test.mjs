import test from "node:test";
import assert from "node:assert/strict";
import {configuredScoutProviders,scoutKey,scoutProviders,scoutCatalog} from "../manager/scout-providers.mjs";
import {contracts,callsLeft} from "../manager/provider-contracts.mjs";
const base={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes"};
test("FreeAI.com and Free.ai never receive each other's key",()=>{
 const env={...base,FREEAI_API_KEY:"key-com",AION_FREEAI_ZERO_SPEND:"confirmed",AION_FREEAICOM_ZERO_SPEND:"confirmed"};
 assert.equal(scoutKey(env,"freeai"),null);
 assert.equal(scoutKey(env,"freeaicom"),"key-com");
 assert.equal(scoutKey({...env,AION_FREEAI_KEY:"key-ai"},"freeai"),"key-ai");
 assert.equal(scoutKey({...env,AION_FREEAI_KEY:"key-ai"},"freeaicom"),"key-com");
});
test("the new gateways need a stored key and a confirmed free account",()=>{
 for(const [name,secret] of [["kitani","KITANI_API_KEY"],["freeaicom","FREEAI_API_KEY"],["dlnew","DLNEW_API_KEY"],["inferall","INFERALL_API_KEY"]]){
  const env={...base,[secret]:"fake"},flag="AION_"+name.toUpperCase()+"_ZERO_SPEND";
  assert.equal(scoutKey(env,name),null);assert.equal(scoutKey({...env,[flag]:"no"},name),null);
  assert.equal(scoutKey({...env,[flag]:"confirmed"},name),"fake");
  const catalog=scoutCatalog(env);
  assert.equal(catalog.providers.find(p=>p.provider===name).keyPresent,true);
  assert.ok(!catalog.candidates.some(p=>p.provider===name));
 }
});
test("InferAll may not replace the free model with another one",async()=>{
 let headers;
 const [p]=configuredScoutProviders({...base,INFERALL_API_KEY:"fake",AION_INFERALL_ZERO_SPEND:"confirmed"},async(url,o)=>{headers=o.headers;return Response.json({choices:[{message:{content:"ok"}}]})});
 assert.equal(await p.complete({role:"r",input:"i"}),"ok");
 assert.equal(headers["X-Inferall-Routing"],"exact");assert.equal(headers.Authorization,"Bearer fake");
});
test("dl.new stays within the uncached weekly allowance",()=>{
 const counted=10000000*(0.955*0.02+0.045);
 assert.ok(contracts.dlnew.aion.tokensDay*7<=counted);
 assert.equal(callsLeft({provider:"dlnew",used:1,tokens:85000,measured:1}),0);
 assert.ok(scoutProviders.kitani.day<scoutProviders.kitani.official.day);
});
