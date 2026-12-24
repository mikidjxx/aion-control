import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import worker from "../src/worker.mjs";
import {TESTS,answerJob,claimJob,localSnapshot} from "../src/browser-engines.mjs";
import {POOL_SCHEMA} from "../src/pool-finder.mjs";
import {saveFocus} from "../src/focus.mjs";
import {createLocalEngines} from "../public/local-engines.mjs";
const now=Date.parse("2026-12-24T01:00:00Z"),me={engine:"ollama",model:"qwen3:1.7b"};
function db(){
 const sql=new DatabaseSync(":memory:");
 return {sql,prepare(q){const st=sql.prepare(q);let a=[];return {bind(...x){assert.ok(x.length<=100);a=x;return this},run:async()=>({meta:st.run(...a)}),first:async()=>st.get(...a)??null,all:async()=>({results:st.all(...a)})}}};
}
const page="Our app sends gifts. "+"Enter the draw from the app after you confirm your phone. ".repeat(6);
const fetcher=async()=>new Response("<html><body>"+page+"</body></html>");
const answer=(want,quote)=>JSON.stringify({requirement:want,quote});
async function ready(focus="pools"){
 const DB=db(),env={DB};DB.sql.exec(POOL_SCHEMA);await saveFocus(DB,focus,now);
 for(let i=0;i<TESTS.length;i++){
  const {job}=await claimJob(env,me,{now:now+i});
  assert.equal(job.kind,"test");
  await answerJob(env,{id:job.id,engine:"ollama",ms:900,text:answer(TESTS[i].want,TESTS[i].text.slice(0,40))},{now:now+i});
 }
 return {env,DB};
}
const add=(DB,url,x={})=>DB.sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,verdict,reasons,network,ai_provider,next_check_at) VALUES(?,?,?,?,?,?,?,?,?,?)").run(url,"t","s","a",1,x.verdict??"unverified",x.reasons??'["address_not_mentioned"]',x.network??null,x.ai??null,now+1e9);
test("a model that fails the known pages never receives real ones",async()=>{
 const DB=db(),env={DB};DB.sql.exec(POOL_SCHEMA);await saveFocus(DB,"pools",now);add(DB,"https://a.org/");
 for(let i=0;i<TESTS.length;i++){
  const {job}=await claimJob(env,me,{now:now+i});
  assert.equal((await answerJob(env,{id:job.id,engine:"ollama",text:answer("none",TESTS[i].text.slice(0,40))},{now:now+i})).score,i?0:1);
 }
 assert.deepEqual(await claimJob(env,me,{now:now+9,fetcher}),{job:null,reason:"test_not_passed"});
 assert.equal((await claimJob(env,me,{now:now+2*86400000,fetcher})).job.kind,"test");
});
test("a real page is judged with a quote checked by AION, and an opinion never promotes it",async()=>{
 const {env,DB}=await ready();
 add(DB,"https://a.org/");add(DB,"https://nano.org/",{network:"nano"});add(DB,"https://read.org/",{ai:"groq"});
 const {job}=await claimJob(env,me,{now:now+9,fetcher});
 assert.equal(job.kind,"pool");assert.match(job.input,/confirm your phone/);
 assert.equal((await answerJob(env,{id:job.id,engine:"ollama",text:answer("none","words that are not there")},{now:now+10})).error,"unsupported_evidence");
 assert.deepEqual(await claimJob(env,me,{now:now+11,fetcher}),{job:null,reason:"no_pages"});
 const again=(await claimJob(env,{...me},{now:now+3600000*25,fetcher})).job;
 assert.equal(again.kind,"test","the known pages come back every day");
 DB.sql.exec("DELETE FROM local_jobs WHERE kind='pool'");
 const {job:second}=await claimJob(env,me,{now:now+12,fetcher});
 const r=await answerJob(env,{id:second.id,engine:"ollama",text:answer("none","Our app sends gifts.")},{now:now+13});
 assert.equal(r.status,"done");
 const row=DB.sql.prepare("SELECT * FROM pool_candidates WHERE url='https://a.org/'").get();
 assert.deepEqual([row.verdict,row.reasons,row.ai_provider,!!row.page_mark],["needs_human",'["engine_opinion"]',"ollama",true]);
 await assert.rejects(answerJob(env,{id:second.id,engine:"ollama",text:answer("none","Our app sends gifts.")},{now:now+14}),/Unknown job/);
});
test("an opinion that arrived meanwhile is kept, and other tasks get no pages",async()=>{
 const {env,DB}=await ready();add(DB,"https://a.org/");
 const {job}=await claimJob(env,me,{now:now+9,fetcher});
 DB.sql.exec("UPDATE pool_candidates SET ai_provider='groq'");
 assert.equal((await answerJob(env,{id:job.id,engine:"ollama",text:answer("account","after you confirm your phone")},{now:now+10})).error,"already_read");
 assert.equal(DB.sql.prepare("SELECT ai_provider FROM pool_candidates").get().ai_provider,"groq");
 DB.sql.exec("UPDATE pool_candidates SET ai_provider=NULL,next_check_at=9e15;DELETE FROM local_jobs WHERE kind='pool'");
 assert.equal((await claimJob(env,me,{now:now+11,fetcher})).reason,"no_pages","discarded pools stay discarded");
 const other=await ready("paid_work");add(other.DB,"https://a.org/");
 assert.equal((await claimJob(other.env,me,{now:now+9,fetcher})).reason,"other_focus");
 assert.equal((await claimJob({...env,AION_PAUSED:"true"},me,{now})).reason,"paused");
});
test("only the dashboard can take jobs, and models that run elsewhere are refused",async()=>{
 const env={DB:db(),AION_VIEW_TOKEN:"t"},call=(body,token="t",method="POST")=>worker.fetch(new Request("https://x.dev/api/local-jobs",{method,headers:{Authorization:"Bearer "+token},...(method==="POST"?{body:JSON.stringify(body)}:{})}),env,{waitUntil(){}});
 assert.equal((await call({action:"claim",...me},"no")).status,401);
 assert.equal((await call(null,"no","GET")).status,401);
 assert.equal((await call({action:"claim",engine:"ollama",model:"gpt-oss:120b-cloud"})).status,400);
 assert.equal((await call({action:"claim",engine:"groq",model:"x"})).status,400);
 assert.equal((await call({action:"answer",id:"x",engine:"ollama"})).status,409);
 assert.equal((await call({action:"claim",...me})).status,200);
 assert.equal((await (await call(null,"t","GET")).json()).rows.length,1);
 assert.equal((await localSnapshot(db())).available,false);
});
function browser(fetch,extra={}){const store={};return {fetch,localStorage:{getItem:k=>store[k]??null,setItem:(k,v)=>{store[k]=v}},store,...extra}}
test("the page finds the programs and says what is missing",async()=>{
 const win=browser(async(url,o)=>{
  if(url.includes("11434"))return Response.json({data:[{id:"nomic-embed-text"},{id:"kimi:cloud"},{id:"qwen3:4b"}]});
  if(url.includes("1234")&&o.mode==="no-cors")return new Response("");
  throw TypeError("Failed to fetch");
 });
 const l=createLocalEngines({post:async()=>({}),win});await l.detect();
 assert.deepEqual(Object.values(l.state).map(s=>s.status),["unsupported","available","not_allowed","absent"]);
 assert.deepEqual(l.state.ollama.models,["qwen3:4b"]);
});
test("one engine works at a time, stops when told and starts again at the next sign-in",async()=>{
 let busy=0,most=0,answers=0,done;const enough=new Promise(r=>{done=r});
 const win=browser(async url=>{
  if(url.endsWith("/models"))return Response.json({data:[{id:"m"}]});
  most=Math.max(most,++busy);await new Promise(r=>setTimeout(r,5));busy--;
  return Response.json({choices:[{message:{content:"{}"}}]});
 });
 const post=async b=>{if(b.action==="claim")return {job:{id:"1",kind:"test",system:"s",input:"i",schema:{}}};if(++answers===4)done();return {status:"done"}};
 const l=createLocalEngines({post,win,wait:()=>new Promise(r=>setTimeout(r,1))});
 await l.detect();l.start("ollama");l.start("lmstudio");await enough;
 l.close();assert.equal(most,1);assert.equal(l.state.ollama.on,false);
 const next=createLocalEngines({post:async()=>({job:null,reason:"no_pages"}),win});
 await next.resume();assert.equal(next.state.ollama.on,true);assert.equal(next.state.llamacpp.on,false);
 next.stop("ollama");next.stop("lmstudio");assert.equal(JSON.parse(win.store["aion.localEngines"]).ollama.on,false);
});
test("Chrome's own model is downloaded after a click and then answers in the agreed format",async()=>{
 const seen=[];let available="downloadable",open=0,done;const answered=new Promise(r=>{done=r});
 const LanguageModel={availability:async o=>{assert.deepEqual(o.expectedInputs[0].languages,["en"]);return available},
  create:async o=>{open++;o.monitor?.({addEventListener:(_,f)=>f({loaded:.5})});available="available";
   return {prompt:async(input,p)=>{seen.push([o.initialPrompts[0].content,input,p.responseConstraint.type]);return "{}"},destroy(){open--}}}};
 const l=createLocalEngines({win:browser(async()=>{throw TypeError("off")},{LanguageModel}),
  post:async b=>{if(b.action==="claim")return {job:{id:"1",kind:"test",system:"s",input:"i",schema:{type:"object"}}};done(b);return {status:"done"}}});
 await l.resume();assert.equal(l.state.chrome.status,"downloadable");assert.equal(l.state.chrome.on,false,"no download without a click");
 l.start("chrome");assert.equal((await answered).text,"{}");l.stop("chrome");
 assert.deepEqual(seen,[["s","i","object"]]);assert.equal(open,0);assert.equal(l.state.chrome.status,"available");
});
test("two computers with the same engine do not cancel each other's job",async()=>{
 const env={DB:db()},a=(await claimJob(env,me,{now})).job,b=(await claimJob(env,me,{now:now+1})).job;
 for(const job of [a,b])assert.equal((await answerJob(env,{id:job.id,engine:"ollama",text:answer("none",TESTS[0].text.slice(0,40))},{now:now+2})).score,1);
});
test("five refused answers in a row stop the engine",async()=>{
 let answers=0;
 const win=browser(async url=>Response.json(url.endsWith("/models")?{data:[{id:"m"}]}:{choices:[{message:{content:"nonsense"}}]}));
 const l=createLocalEngines({win,wait:()=>new Promise(r=>setTimeout(r,1)),post:async b=>b.action==="claim"?{job:{id:"1",kind:"pool",system:"s",input:"i",schema:{}}}:(answers++,{status:"failed",error:"invalid_response"})});
 await l.detect();l.start("ollama");
 for(let i=0;i<200&&l.state.ollama.on;i++)await new Promise(r=>setTimeout(r,5));
 l.close();assert.equal(answers,5);assert.equal(l.state.ollama.note,"too_many_failures");
});
