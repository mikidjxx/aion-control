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
