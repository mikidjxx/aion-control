import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {reserveZeroGPU} from "../src/zerogpu-admission.mjs";
const now=Date.UTC(2026,11,29);
function fixture(){
 const sql=new DatabaseSync(":memory:");
 const db={prepare(q){const stmt=sql.prepare(q);let args=[];return {bind(...a){args=a;return this},run(){return {meta:stmt.run(...args)}}}}};
 const quota={seconds:{left:300,of:300,back:new Date(now+3600000).toISOString()},turns:{left:8,of:8,back:new Date(now+7200000).toISOString()}};
 const reserve=(id,seconds,extra={})=>reserveZeroGPU(db,{id,seconds,quota,observedAt:now,now,...extra});
 return {reserve,quota,sql};
}
test("concurrent GPU reservations cannot exceed 95 percent",async()=>{
 const {reserve}=fixture();
 const results=await Promise.all(Array.from({length:5},(_,i)=>reserve("job"+i,90)));
 assert.equal(results.filter(Boolean).length,3);
 assert.equal(await reserve("job0",1),false);
 assert.equal(await reserve("extra",16),false);
 assert.equal(await reserve("last",15),true);
});
test("run quota is independent of seconds",async()=>{
 const {reserve}=fixture();
 for(let i=0;i<7;i++)assert.equal(await reserve("run"+i,1),true);
 assert.equal(await reserve("eighth",1),false);
});
test("missing, stale and invalid observations fail closed",async()=>{
 const {reserve,quota}=fixture();
 assert.equal(await reserve("a",30,{observedAt:now-15001}),false);
 assert.equal(await reserve("b",30,{quota:{seconds:quota.seconds}}),false);
 assert.equal(await reserve("c",30,{quota:{...quota,seconds:{...quota.seconds,back:"invalid"}}}),false);
 assert.equal(await reserve("d",0),false);
});
test("seconds reset does not release run reservations",async()=>{
 const {reserve,quota}=fixture();
 for(let i=0;i<7;i++)assert.equal(await reserve("run"+i,1),true);
 const later=now+3600001;
 const fresh={...quota,seconds:{...quota.seconds,back:new Date(later+3600000).toISOString()}};
 assert.equal(await reserve("new",1,{now:later,observedAt:later,quota:fresh}),false);
});
