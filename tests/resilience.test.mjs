import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {resilient} from "../manager/resilience.mjs";
function memory(){
 const sql=new DatabaseSync(":memory:");
 sql.exec("CREATE TABLE ai_provider_backoff(provider TEXT PRIMARY KEY,cooldown_until INTEGER NOT NULL,reason TEXT NOT NULL)");
 let params=[];
 const db={prepare(q){const st=sql.prepare(q);const api={bind(...a){params=a;return api},run:()=>({meta:st.run(...params)}),first:()=>st.get(...params)};return api}};
 return {sql,db};
}
const failing=()=>({id:"groq:mock",complete:async()=>{throw Error("Provider unavailable: 503")}});
test("an isolated failure costs no database write",async()=>{
 const {sql,db}=memory();
 const wrapped=resilient(failing(),{db,now:()=>1000,threshold:2});
 await assert.rejects(wrapped.complete({}),/503/);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM ai_provider_backoff").get().n,0,"one failure does not trip the breaker");
});
test("the breaker trips on the second failure and is visible to another instance",async()=>{
 const {sql,db}=memory();
 const wrapped=resilient(failing(),{db,now:()=>1000,threshold:2,cooldownMs:300000});
 await assert.rejects(wrapped.complete({}),/503/);
 await assert.rejects(wrapped.complete({}),/503/);
 const row=sql.prepare("SELECT provider,cooldown_until,reason FROM ai_provider_backoff WHERE provider='groq'").get();
 assert.equal(row.provider,"groq");
 assert.equal(row.cooldown_until,301000);
 assert.equal(row.reason,"repeated_failures");
 // A second instance, with no local state, honours the shared cooldown.
 const other=resilient({id:"groq:mock",complete:async()=>"ok"},{db,now:()=>1500});
 await assert.rejects(other.complete({}),/cooling down/);
 // Once the cooldown expires it works again.
 const later=resilient({id:"groq:mock",complete:async()=>"ok"},{db,now:()=>301001});
 assert.equal(await later.complete({}),"ok");
});
test("a rate limit rests fifteen minutes and keeps its name",async()=>{
 const {sql,db}=memory();
 const p=resilient({id:"kilo:mock",complete:async()=>{throw Error("Provider unavailable: 429")}},{db,now:()=>2000,threshold:2});
 await assert.rejects(p.complete({}),/429/);
 await assert.rejects(p.complete({}),/429/);
 const row=sql.prepare("SELECT cooldown_until,reason FROM ai_provider_backoff WHERE provider='kilo'").get();
 assert.equal(row.cooldown_until,2000+15*60000);
 assert.equal(row.reason,"rate_limit");
});
test("without a database the breaker still works, in memory",async()=>{
 const p=resilient(failing(),{now:()=>1000,threshold:2});
 await assert.rejects(p.complete({}),/503/);
 await assert.rejects(p.complete({}),/503/);
 await assert.rejects(p.complete({}),/cooling down/);
 assert.equal(p.health().failures,0);
});

test("default breaker trips after three failures for five minutes",async()=>{
 const {sql,db}=memory();
 const p=resilient(failing(),{db,now:()=>1000});
 for(let i=0;i<2;i++)await assert.rejects(p.complete({}),/503/);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM ai_provider_backoff").get().n,0);
 await assert.rejects(p.complete({}),/503/);
 assert.equal(sql.prepare("SELECT cooldown_until FROM ai_provider_backoff").get().cooldown_until,301000);
});
test("explicit longer provider retry delay is preserved",async()=>{
 const {sql,db}=memory();
 const p=resilient({id:"groq:mock",complete:async()=>{throw Object.assign(Error("Provider unavailable: 429"),{retryAfterMs:3600000})}},{db,now:()=>1000});
 for(let i=0;i<3;i++)await assert.rejects(p.complete({}),/429/);
 assert.equal(sql.prepare("SELECT cooldown_until FROM ai_provider_backoff").get().cooldown_until,3601000);
});
