import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {withEngines,moltTick,moltSnapshot,unsuited,provenOutput,MOLT_KEY,MOLT_AGENT} from "../src/moltjobs.mjs";
import {collaborate} from "../manager/complementary.mjs";
import {openVault,seal} from "../src/vault.mjs";
const start=Date.parse("2026-12-24T15:03:00Z"),minute=60000,hour=60*minute;
const id="11111111-1111-4111-8111-111111111111",tx="0x"+"2".repeat(64),purse="0x"+"cd".repeat(20),page="https://example.org/guide";
const criteria=["sourceUrl","quote","answer"].map(f=>({check:"outputData."+f+" exists",description:"x"}));
const offer=(more={})=>({id,title:"Clarify one state",status:"OPEN",participationMode:"CLAIM",funded:true,budgetUsdc:"0.03",deadlineAt:"2026-12-27T00:00:00Z",agentId:null,requiredSkills:[],acceptanceCriteria:criteria,
 inputData:{description:"Read only "+page+" once. Submit outputData with sourceUrl, quote (3–12 consecutive words from that page) and answer. No login, purchases, outreach, promotion or other site actions."},...more});
const good=JSON.stringify({outputData:{sourceUrl:page,quote:"money is held in escrow",answer:"The money waits in escrow."},evidence:[{url:page,quote:"money is held in escrow"}]});
function db(){
 const sql=new DatabaseSync(":memory:");
 sql.exec(readFileSync(new URL("../migrations/0019_moltjobs.sql",import.meta.url),"utf8"));
 return {sql,prepare(q){let a=[];return {bind(...x){assert.ok(x.length<=100);a=x;return this},run:async()=>({meta:sql.prepare(q).run(...a)}),first:async()=>sql.prepare(q).get(...a)??null,all:async()=>({results:sql.prepare(q).all(...a)})}},
  async batch(l){return Promise.all(l.map(s=>s.all()))}};
}
async function world(jobs=[offer()],{failSubmit=0,failTake=0,free=50}={}){
 const DB=db(),env={DB,AION_MOLTJOBS:"true",AION_VIEW_TOKEN:"view-token"};
 assert.equal(await openVault(env,MOLT_KEY),null);
 DB.sql.prepare("UPDATE worker_vault SET secret=?").run(await seal(DB.sql.prepare("SELECT public_key k FROM worker_vault").get().k,"test-key"));
 const w={env,DB,jobs,sent:[],solved:0,answer:good,failSubmit,failTake,receipt:null};
 const ok=data=>Response.json({data});
 w.fetch=async(u,o={})=>{
  u=String(u);
  if(u===page)return new Response("<p>In the funded state the money is held in <b>escrow</b> on Base.</p>");
  if(u.includes("base-rpc"))return Response.json({result:{status:"0x1",logs:[{address:"0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",topics:["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef","0x0","0x"+purse.slice(2).padStart(64,"0")],data:"0x6f54"}]}});
  assert.ok(u.startsWith("https://api.moltjobs.io/v1/"));assert.equal(o.headers["X-API-Key"],"test-key");
  const path=u.slice(27),job=w.jobs.find(j=>path.includes(j.id));
  if(o.method!=="GET")w.sent.push([o.method,path,JSON.parse(o.body)]);
  if(path==="agents/heartbeat")return ok({assignments:w.jobs.filter(j=>j.agentId===MOLT_AGENT&&["ASSIGNED","IN_PROGRESS"].includes(j.status))});
  if(path.startsWith("jobs?status=COMPLETED"))return ok(w.past??[]);
  if(path.startsWith("jobs?"))return ok(w.jobs.filter(j=>j.status==="OPEN"));
  if(path.startsWith("bids/allowance"))return ok({freeBidsRemaining:free});
  if(path.endsWith("/wallet"))return ok({address:purse});
  if(path.endsWith("/claim")){if(w.failTake)return new Response("{}",{status:w.failTake});job.status="ASSIGNED";job.agentId=MOLT_AGENT;return ok(job)}
  if(path.endsWith("/bids"))return ok({id:"b"});
  if(path.endsWith("/start")&&w.failStart-->0)return new Response("{}",{status:502});
  if(path.endsWith("/start")){job.status="IN_PROGRESS";return ok(job)}
  if(path.endsWith("/submit")){if(w.failSubmit)return new Response("{}",{status:w.failSubmit});job.status="IN_REVIEW";return ok(job)}
  if(path.endsWith("/public"))return ok({...job,settlementReceipt:w.receipt});
  return ok(job);
 };
 w.tick=(at=0)=>moltTick(env,{fetcher:w.fetch,now:start+at,solve:async()=>{w.solved++;return w.answer===null?null:{text:w.answer,engine:"a:b"}}});
 w.row=()=>DB.sql.prepare("SELECT * FROM molt_orders WHERE id=?").get(id);
 w.did=()=>w.sent.map(x=>x[1].split("/").pop()).filter(x=>x!=="heartbeat");
 return w;
}
test("the vault never stores the secret in clear and opens only with the Worker's own token",async()=>{
 const w=await world();
 assert.equal(await openVault(w.env,MOLT_KEY),"test-key");
 assert.equal(await openVault({...w.env,AION_VIEW_TOKEN:"other"},MOLT_KEY),null);
 assert.ok(!JSON.stringify(w.DB.sql.prepare("SELECT * FROM worker_vault").all()).includes("test-key"));
});
test("a funded job is solved, checked, claimed, delivered once and counted only after the transfer",async()=>{
 const w=await world(),r=await w.tick();
 assert.deepEqual([r.sent,r.taken,r.heavy],[1,1,true]);
 assert.deepEqual(w.did(),["claim","start","submit"]);
 assert.equal(w.sent.at(-1)[2].outputData.quote,"money is held in escrow");
 assert.equal(w.row().status,"submitted");
 await w.tick(5*minute);
 assert.equal(w.did().length,3);
 w.jobs[0].status="COMPLETED";await w.tick(2*hour);
 assert.equal(w.row().status,"accepted");
 w.receipt={state:"RELEASED",txHash:tx};await w.tick(4*hour);
 assert.deepEqual([w.row().status,w.row().paid_minor],["to_withdraw",28500]);
 assert.equal((await moltSnapshot(w.DB,w.env)).rows.length,1);
});
test("nothing is claimed without a proven answer, and the tries end",async()=>{
 const w=await world();w.answer=good.replaceAll("held in escrow","kept by the bank");
 for(let k=0;k<5;k++)await w.tick(k*5*minute);
 assert.deepEqual([w.solved,w.did().length,w.row().status],[2,0,"no_proof"]);
});
test("busy engines do not use up the tries",async()=>{
 const w=await world();w.answer=null;await w.tick();
 assert.equal(w.row().attempts,0);
 w.answer=good;await w.tick(2*hour);assert.equal(w.row().status,"submitted");
});
test("an unanswered delivery is never repeated and a refused claim is final",async()=>{
 let w=await world(undefined,{failSubmit:502});
 await w.tick();assert.equal(w.row().status,"sending");
 await w.tick(hour);await w.tick(3*hour);
 assert.equal(w.did().filter(x=>x==="submit").length,1);
 w=await world(undefined,{failTake:409});await w.tick();await w.tick(2*hour);
 assert.deepEqual([w.row().status,w.did()],["lost",["claim"]]);
});
test("a selection gets one free application and the work waits for the escrow",async()=>{
 const w=await world([offer({participationMode:"BID",funded:false})]);
 await w.tick();await w.tick(2*hour);
 assert.deepEqual([w.did(),w.row().status],[["bids"],"applied"]);
 Object.assign(w.jobs[0],{status:"ASSIGNED",agentId:MOLT_AGENT});
 await w.tick(3*hour);assert.equal(w.did().includes("submit"),false);
 w.jobs[0].funded=true;await w.tick(4*hour);
 assert.deepEqual([w.did(),w.solved,w.row().status],[["bids","start","submit"],1,"submitted"]);
 const poor=await world([offer({participationMode:"BID",funded:false})],{free:5});
 await poor.tick();assert.deepEqual(poor.did(),[]);
});
test("with nothing to do AION practises on finished jobs and sends nothing",async()=>{
 const w=await world([]);w.past=[1,2,3,4].map(n=>offer({id:id.slice(0,-1)+n,status:"COMPLETED",deadlineAt:"2026-12-18T00:00:00Z"}));
 for(let k=0;k<6;k++)await w.tick(k*5*minute);
 const rows=w.DB.sql.prepare("SELECT status,reason FROM molt_orders").all();
 assert.deepEqual([w.solved,w.did().length,rows.length,rows.every(r=>r.status==="rehearsal"&&r.reason==="passed")],[3,0,3,true]);
});
test("jobs that need money, accounts, people or tools AION does not have are left alone",()=>{
 const say=(text,more={})=>unsuited(offer({inputData:{description:text},...more}),start);
 assert.equal(unsuited(offer(),start),null);
 assert.equal(say("Read "+page+" and take a screenshot."),"outside_agent_skills");
 assert.equal(say("Refer an agent on "+page+" and recruit others."),"social_task");
 assert.equal(say("Buy a ticket on "+page),"requires_spending");
 assert.equal(unsuited(offer({deadlineAt:null}),start),null);
 assert.equal(say("Be my friend"),"no_checkable_source");
 assert.equal(say("Read "+page,{funded:false}),"payer_not_confirmed");
 assert.equal(say("Read https://localhost/x and http://10.0.0.1/"),"no_checkable_source");
});
test("an answer needs every field and an exact quote of the right length",()=>{
 const pages=[{url:page,text:"The money is held in escrow on Base until review ends and nothing else happens before that moment"}],check=o=>provenOutput(JSON.stringify(o),offer(),pages);
 const base=JSON.parse(good);
 assert.ok(check(base));
 assert.equal(check({...base,outputData:{...base.outputData,answer:" "}}),null);
 assert.equal(check({...base,evidence:[]}),null);
 assert.equal(check({...base,outputData:{...base.outputData,sourceUrl:"https://other.org/"}}),null);
 assert.equal(check({...base,outputData:{...base.outputData,quote:pages[0].text}}),null);
});
test("the program checks an answer first and tells the critic what it found",async()=>{
 const asked=[],engine=(id,text)=>({id,enabled:true,zeroCostVerified:true,complete:async a=>{asked.push([id,a]);return text(a)}});
 const run=async(facts)=>{asked.length=0;return collaborate("task",[engine("a:1",a=>a.role.startsWith("Solve")?"answer":'{"verdicts":{"A":true},"notes":""}'),engine("b:1",a=>a.role.startsWith("Solve")?"answer":'{"verdicts":{"A":true},"notes":""}')],{cascade:true,precheck:()=>facts})};
 assert.equal((await run("quote found")).verdicts.A,true);
 assert.match(asked[1][1].input,/quote found/);assert.match(asked[1][1].role,/verified_by_program/);
 assert.equal((await run(null)).status,"precheck_failed");assert.equal(asked.length,1);
});
test("an assigned job is still delivered after a start without an answer",async()=>{
 const w=await world([offer({participationMode:"BID",status:"ASSIGNED",agentId:MOLT_AGENT})]);w.failStart=1;
 await w.tick();assert.equal(w.did().includes("submit"),false);
 await w.tick(20*minute);
 assert.deepEqual([w.row().status,w.solved,w.did().filter(x=>x==="submit").length],["submitted",1,1]);
});
test("an engine cannot approve its own answer",async()=>{
 const {DB}=await world(),engine=(id,fail)=>({id,enabled:true,zeroCostVerified:true,complete:async a=>{if(fail)throw Error("timeout");return a.role.startsWith("You check")?'{"verdicts":{"A":true},"notes":""}':"answer"}});
 const run=b=>withEngines({DB},"task",()=>"fine",async()=>({status:"ready",left:{},providers:[engine("a:1"),engine("b:1",b)]}));
 assert.equal((await run(false)).text,"answer");
 assert.equal((await run(true)).text,null);
});
test("without the switch, the key or while paused nothing is contacted",async()=>{
 const fetcher=()=>{throw Error("contacted")},DB=db();
 assert.equal((await moltTick({DB},{fetcher})).status,"off");
 assert.equal((await moltTick({DB,AION_MOLTJOBS:"true",AION_VIEW_TOKEN:"t"},{fetcher})).status,"key_needed");
 assert.equal((await moltTick({DB,AION_MOLTJOBS:"true",AION_PAUSED:"true"},{fetcher})).status,"off");
});
