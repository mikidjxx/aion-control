import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {database} from "./helpers/d1.mjs";
import {syncTursoArchive,tursoSnapshot,recallTursoArchive,publicLesson,TURSO_LIMITS} from "../manager/turso-archive.mjs";
import {remember,recall} from "../manager/shared-memory.mjs";
const H=3600000,now=Date.UTC(2026,11,27,10);
function remote(){
 const sql=new DatabaseSync(":memory:"),seen=[];
 const fetcher=async(url,o)=>{
  assert.equal(url,"https://aion-memory-demo.turso.io/v2/pipeline");assert.equal(o.redirect,"error");assert.equal(o.headers.Authorization,"Bearer fake-only-test");
  const {requests}=JSON.parse(o.body);seen.push(requests);
  const results=requests.map(r=>{
   if(r.type==="close")return {type:"ok",response:{type:"close"}};
   assert.equal(r.type,"execute");
   const q=sql.prepare(r.stmt.sql),args=r.stmt.args.map(a=>a.type==="integer"?Number(a.value):a.value);
   let rows=[],affected_row_count=0;
   if(/^SELECT/i.test(r.stmt.sql))rows=q.all(...args).map(row=>Object.values(row).map(v=>({type:typeof v==="number"?"integer":"text",value:String(v)})));
   else affected_row_count=Number(q.run(...args).changes);
   return {type:"ok",response:{type:"execute",result:{rows,affected_row_count}}};
  });
  return Response.json({baton:null,base_url:null,results});
 };
 return {sql,seen,fetcher};
}
const env=()=>({DB:database(),AION_SHARED_MEMORY:"yes",AION_TURSO_URL:"libsql://aion-memory-demo.turso.io",AION_TURSO_TOKEN:"fake-only-test",AION_TURSO_ZERO_SPEND:"confirmed"});
const note=(key,text="Montatore: utilizzare sottotitoli leggibili in due righe")=>({key:"Montatore:https://docs.example.com/"+key,kind:"mestiere",engine:"talos",text});
const sync=(e,r,t=now)=>syncTursoArchive(e,{fetcher:r.fetcher,now:t});
test("Turso is inert without an explicit free-only confirmation or valid endpoint",async()=>{
 const e=env(),r=remote();
 for(const x of [{AION_TURSO_ZERO_SPEND:""},{AION_TURSO_URL:"https://evil.turso.io.example.com"},{AION_TURSO_URL:"https://foo.turso.io:444"},{AION_TURSO_URL:"https://foo.turso.io/?token=x"},{AION_PAUSED:"true"}])assert.equal((await sync({...e,...x},r)).status,"disabled");
 assert.equal(r.seen.length,0);
 assert.equal((await tursoSnapshot({...e,AION_TURSO_ZERO_SPEND:""})).state,"awaiting_free_confirmation");
});
test("synthetic round trip precedes real lesson writes; sync is idempotent and only copies safe public knowledge",async()=>{
 const e=env(),r=remote();
 await remember(e,[note("good"),note("bad","Contattare user@example.com per ottenere il risultato"),{...note("secret","Le credenziali interne sono riservate al personale"),kind:"private"}],now-1);
 assert.equal((await sync(e,r)).status,"verified");
 assert.equal(r.sql.prepare("SELECT COUNT(*) n FROM aion_lessons").get().n,0);
 assert.equal((await sync(e,r)).status,"waiting");
 assert.deepEqual(await sync(e,r,now+H),{status:"synced",copied:1,skipped:1});
 assert.equal(r.sql.prepare("SELECT COUNT(*) n FROM aion_lessons").get().n,1);
 const first=r.sql.prepare("SELECT * FROM aion_lessons").get();assert.match(first.id,/^[a-f0-9]{64}$/);assert.equal(first.kind,"mestiere");assert.equal(first.created_at,now-1);
 assert.equal((await sync(e,r,now+2*H)).status,"empty");
 assert.equal(e.DB.sql.prepare("SELECT COUNT(*) n FROM ai_shared_memory").get().n,3);
 assert.ok(!JSON.stringify(r.seen).includes("user@example.com"));assert.ok(!JSON.stringify(r.seen).includes("https://docs.example.com"));
 await remember(e,[note("good","Montatore: sottotitoli leggibili in due righe con caratteri grandi")],now+2*H);
 assert.equal((await sync(e,r,now+3*H)).copied,1);assert.equal(r.sql.prepare("SELECT COUNT(*) n FROM aion_lessons").get().n,1);
 const state=await tursoSnapshot(e,now+3*H);assert.equal(state.state,"verified");assert.equal(state.copied,2);assert.equal(state.skipped,1);assert.ok(!JSON.stringify(state).includes("fake-only-test"));
});
test("a 402 blocks future requests without deleting local memories or exposing the response",async()=>{
 const e=env();let calls=0;
 const r={fetcher:async()=>{calls++;return new Response("sensitive secret detail",{status:402})}};
 await remember(e,[note("good")],now-1);
 assert.deepEqual(await sync(e,r),{status:"blocked",error:"HTTP 402"});
 assert.equal((await sync(e,r,now+2*H)).status,"blocked");assert.equal(calls,1);
 assert.equal(e.DB.sql.prepare("SELECT COUNT(*) n FROM ai_shared_memory").get().n,1);
 assert.equal((await tursoSnapshot(e,now)).monthlyCalls,1);
});
test("budgets are durable and credential rotation never resets the lifetime estimate",async()=>{
 const e=env(),r=remote();await sync(e,r);
 e.DB.sql.prepare("UPDATE turso_archive_state SET estimated_bytes=?").run(TURSO_LIMITS.lifetimeEstimatedBytes);
 await remember(e,[note("good")],now-1);
 assert.equal((await sync(e,r,now+H)).status,"budget_or_busy");
 assert.equal(r.seen.length,1);
 assert.equal((await sync({...e,AION_TURSO_RESET:"operator-reviewed"},r,now+2*H)).status,"budget_or_busy");
 assert.equal(r.seen.length,1);
});
test("remote history recall is optional, bounded, and sends no local search prompt",async()=>{
 const e=env(),r=remote();await remember(e,[note("good")],now-1);await sync(e,r);await sync(e,r,now+H);
 assert.deepEqual(await recallTursoArchive(e,"mestiere",now,{now:now+2*H,fetcher:r.fetcher}),[]);
 e.AION_TURSO_RECALL="yes";
 assert.deepEqual(await recallTursoArchive(e,"mestiere",now,{now:now+2*H,fetcher:r.fetcher}),[note("good").text]);
 assert.deepEqual(await recallTursoArchive(e,"mestiere",now,{now:now+2*H,fetcher:r.fetcher}),[]);
 const q=r.seen.at(-1)[0].stmt;assert.match(q.sql,/LIMIT \?/);assert.deepEqual(q.args.map(x=>x.value),["mestiere",String(now),String(TURSO_LIMITS.recallBatch)]);
});
test("oversized or untrusted source data fails the public-lesson filter",()=>{
 const base={id:"mestiere:Montatore:https://example.com/learn",kind:"mestiere",text:"Una nota pubblica e utile per gli agenti",engine:"talos",created_at:now,times:1};
 assert.equal(publicLesson(base),true);
 for(const x of [{text:"Una chiave privata 0x"+ "a".repeat(40)},{text:"Contattare x@example.com per una verifica"},{id:"mestiere:https://localhost/a"},{kind:"private"},{text:"a".repeat(501)}])assert.equal(publicLesson({...base,...x}),false);
});

test("duplicate hourly deliveries cannot repeat the same diagnostic or upload",async()=>{
 const e=env(),r=remote();
 const a=await Promise.all([sync(e,r),sync(e,r)]);assert.equal(a.filter(x=>x.status==="verified").length,1);assert.equal(r.seen.length,1);
 await remember(e,[note("good")],now);
 const b=await Promise.all([sync(e,r,now+H),sync(e,r,now+H)]);assert.equal(b.filter(x=>x.status==="synced").length,1);assert.equal(r.seen.length,2);
});
test("a successful HTTP status with a quota error still blocks the archive",async()=>{
 const e=env();let calls=0;
 const r={fetcher:async(url,o)=>{calls++;return Response.json({results:JSON.parse(o.body).requests.map(()=>({type:"error",error:{code:"SQLITE_FULL",message:"usage limit reached"}}))})}};
 assert.equal((await sync(e,r)).status,"blocked");
 assert.equal((await sync(e,r,now+H)).status,"blocked");assert.equal(calls,1);
});
test("a missing remote readback never acknowledges or removes local lessons",async()=>{
 const e=env(),r=remote();await sync(e,r);await remember(e,[note("good")],now);
 const fake={fetcher:async(url,o)=>{const response=await r.fetcher(url,o),data=await response.json();data.results[1].response.result.rows=[];return Response.json(data)}};
 assert.equal((await sync(e,fake,now+H)).error,"invalid_write_count");
 assert.equal(e.DB.sql.prepare("SELECT COUNT(*) n FROM turso_archive_seen").get().n,0);
 assert.equal(e.DB.sql.prepare("SELECT COUNT(*) n FROM ai_shared_memory").get().n,1);
 assert.equal((await sync(e,r,now+2*H)).status,"synced");
 assert.equal(r.sql.prepare("SELECT COUNT(*) n FROM aion_lessons").get().n,1);
});

import {tursoDiagnosticRequest} from "../functions/api/turso.js";
test("manual operator check requires authentication and cannot force a real-memory upload",async()=>{
 const e={...env(),AION_VIEW_TOKEN:"dashboard-only"},r=remote();
 const call=(token,method="POST",time=now)=>tursoDiagnosticRequest({env:e,request:new Request("https://aion.test/api/turso/diagnostic",{method,headers:{Authorization:"Bearer "+token}})},{now:time,fetcher:r.fetcher});
 assert.equal((await call("wrong")).status,401);
 assert.equal((await call("dashboard-only","GET")).status,405);assert.equal(r.seen.length,0);
 await remember(e,[note("good")],now-1);
 assert.equal((await (await call("dashboard-only")).json()).status,"verified");
 assert.equal(r.sql.prepare("SELECT COUNT(*) n FROM aion_lessons").get().n,0);
 assert.equal((await (await call("dashboard-only","POST",now+2*H)).json()).status,"verified");assert.equal(r.seen.length,1);
 assert.equal((await sync(e,r,now+2*H)).copied,1);
});
test("manual diagnostic respects operator pause and does not access the provider",async()=>{
 const e={...env(),AION_VIEW_TOKEN:"dashboard-only",AION_PAUSED:"true"},r=remote();
 const response=await tursoDiagnosticRequest({env:e,request:new Request("https://aion.test/api/turso/diagnostic",{method:"POST",headers:{Authorization:"Bearer dashboard-only"}})},{now,fetcher:r.fetcher});
 assert.equal(response.status,409);assert.equal(r.seen.length,0);
});
