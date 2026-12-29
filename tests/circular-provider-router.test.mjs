import test from "node:test";
import assert from "node:assert/strict";
import {selectCircularProvider as select,completeCircularProvider as complete} from "../manager/circular-provider-router.mjs";
const providers=[1,2,3,4].map(id=>({id,eligible:true}));
test("sticky success, failure advances, wraparound and thirty-second spacing",()=>{
 let state={},now=0;
 for(const [id,outcome] of [[1,"failure"],[2,"failure"],[3,"success"],[3,"failure"],[4,"failure"],[1,"success"]]){
  assert.equal(select(providers,state,now),id);
  state=complete(id,outcome,now);
  assert.equal(select(providers,state,now+29999),null);
  now+=30000;
 }
});
test("skip ineligible providers and preserve pending jobs",()=>{
 const p=providers.map(x=>({...x,eligible:x.id===4}));
 assert.equal(select(p,complete(1,"failure",0),30000),4);
 assert.equal(select(p,complete(4,"pending",0),60000),null);
 assert.equal(select([],{},0),null);
 assert.equal(select([{id:1,eligible:false}],{},0),null);
});
