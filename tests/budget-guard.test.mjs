import test from "node:test";
import assert from "node:assert/strict";
import {paidBudgetSnapshot,nearLimit,PAID_WINDOW,metered} from "../src/usage-meter.mjs";
const now=Date.parse("2027-01-02T10:00:00Z");
function db({r=100,w=10,runs=20,dr=1,dw=1,size=1000000,missing=false,broken=false}={}){
 let args=[],reads=0,writes=0;
 return {get args(){return args},get reads(){return reads},get writes(){return writes},prepare(q){
  if(broken)throw Error("unavailable");
  const s={bind(...v){args=v;return s},async all(){reads++;return {results:[{r,w,runs,dr,dw}],meta:{rows_read:5,rows_written:0,...(missing?{}:{size_after:size})}}},async run(){writes++;return {meta:{rows_read:0,rows_written:1}}}};
  return s;
 }};
}
test("32 UTC day buckets cross month boundaries and use actual D1 size metadata",async()=>{
 const d=db(),b=await paidBudgetSnapshot(d,now);
 assert.deepEqual(d.args,["2027-01-02","2027-01-02","2026-12-02","2027-01-02"]);
 assert.equal(b.from,"2026-12-02");assert.equal(b.to,"2027-01-02");
 assert.equal(b.paused,false);assert.equal(b.used.storage_bytes,1000000);
 assert.equal(b.used.cpu_ms_estimate,2000);assert.equal(b.limits.cpu_ms,24000000);assert.equal(b.limits.requests,8000000);
});
test("storage and all internal quotas fail closed at the threshold",async()=>{
 for(const [args,reason] of [[{size:PAID_WINDOW.storage_bytes},"storage_limit"],[{missing:true},"storage_unverified"],[{r:20000000000},"rows_read_limit"],[{w:40000000},"rows_written_limit"],[{runs:240000},"cpu_estimate_limit"],[{runs:8000000},"requests_limit"],[{dw:2000000},"daily_d1_limit"],[{broken:true},"telemetry_unavailable"]]){
  const d=db(args),b=await paidBudgetSnapshot(d,now);
  assert.equal(b.paused,true);assert.ok(b.reasons.includes(reason),reason);assert.equal(await nearLimit(d,now,.8,"paid"),true);
 }
});
test("the API admission pattern performs no accounting write if denied",async()=>{
 const d=db({size:4000000000});
 const response=await metered({DB:d},"dashboard",async env=>{
  const budget=await paidBudgetSnapshot(env.DB,now);
  if(budget.paused){env.DB.used.skipSave=true;return 503;}return 200;
 },now);
 assert.equal(response,503);assert.equal(d.writes,0);assert.equal(d.reads,1);
});
