import test from "node:test";
import assert from "node:assert/strict";
import {selectCircularProvider as select,completeCircularProvider as complete,nextCircleAt} from "../manager/circular-provider-router.mjs";
const providers=[1,2,3,4].map(id=>({id,eligible:true}));
test("sticky success, failure advances only after 60 seconds, and wraparound",()=>{
 let state={},now=12345;
 for(const [id,outcome] of [[1,"failure"],[2,"failure"],[3,"success"],[3,"failure"],[4,"failure"],[1,"success"]]){
  assert.equal(select(providers,state,now),id);
  state=complete(id,outcome,now);
  if(outcome==="failure"){
   assert.equal(state.nextAt,now+60000);
   assert.equal(select(providers,state,now+59999),null);
   now+=60000;
  }else assert.equal(state.nextAt,now);
 }
});
test("skip ineligible providers and preserve pending jobs",()=>{
 const p=providers.map(x=>({...x,eligible:x.id===4}));
 assert.equal(select(p,complete(1,"failure",0),59999),null);
 assert.equal(select(p,complete(1,"failure",0),60000),4);
 assert.equal(select(p,complete(4,"pending",0),60000),null);
 assert.equal(select([],{},0),null);
 assert.equal(select([{id:1,eligible:false}],{},0),null);
});
test("exhausted circle resumes after a full minute",()=>{
 const state=complete(4,"failure",12345);
 assert.equal(nextCircleAt(12345),72345);
 assert.equal(select(providers,state,72344),null);
 assert.equal(select(providers,state,72345),1);
});


import {productionMediaTurn} from "../src/studio-focus.mjs";
test("due drawing is not preempted by a running Modal workshop",async()=>{
 const calls=[],tracks={
  studio:async()=>{calls.push("studio");return {did:"episode"}},
  clip:async()=>{calls.push("clip");return {did:"nothing"}},
  modal:async()=>{calls.push("modal");return {did:"nothing",why:"running"}}
 };
 assert.equal(await productionMediaTurn({stage:"draw"},true,tracks),true);
 assert.deepEqual(calls,["studio"]);
 calls.length=0;
 assert.equal(await productionMediaTurn({stage:"draw"},false,tracks),false,"other diagnostics may recover while the drawing waits");
 assert.deepEqual(calls,["modal"]);
 calls.length=0;
 assert.equal(await productionMediaTurn({stage:"render"},true,tracks),true,"the active render callback must still be respected");
 assert.deepEqual(calls,["clip","modal"]);
});

import {shortComboChoice,rememberShortCombo,SHORT_COMBOS} from "../src/studio-adaptive.mjs";
test("short combos first: use a complete compatible recipe, then another recipe, then the circle",()=>{
 const available={image:["Hugging Face","PixelSter"],motion:["huggingface","pixelster"]};
 const first=shortComboChoice({stage:"writer",eligible:["groq","kitani","zai"],available,now:0});
 assert.deepEqual(first,{mode:"combo",provider:"groq",combo:"groq-hf"});
 const b={copione:{titolo:"finished"}};
 rememberShortCombo(b,"script",first,0);
 const fail=complete("Hugging Face","failure",0);
 assert.equal(shortComboChoice({stage:"image",eligible:available.image,preferred:b.short_combo.id,available,state:{...fail,visited:["Hugging Face"]},now:59999}).mode,"wait");
 const next=shortComboChoice({stage:"image",eligible:available.image,preferred:b.short_combo.id,available,state:{...fail,visited:["Hugging Face"]},now:60000});
 assert.deepEqual(next,{mode:"combo",provider:"PixelSter",combo:"groq-pixel-hf"});
 rememberShortCombo(b,"draw",next,60000);
 const motion=shortComboChoice({stage:"motion",eligible:["pixelster"],preferred:b.short_combo.id,now:120000});
 assert.equal(motion.provider,"pixelster");
 assert.equal(b.copione.titolo,"finished");assert.equal(b.short_combo.history.length,2);
 assert.equal(shortComboChoice({stage:"writer",eligible:["zai"],available,now:0}).mode,"circle");
 assert.equal(shortComboChoice({stage:"writer",eligible:["groq"],available:{image:[],motion:[]},now:0}).mode,"circle");
 assert.ok(SHORT_COMBOS.length>=8);
});
