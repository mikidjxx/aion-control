import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {buildBrief,parseReview,localReview,specialists,isolate} from "../src/adviser.mjs";
import {poolReason} from "../src/free-pool.mjs";
import {cloudCompute} from "../src/cloud-compute.mjs";
import {publicReason} from "../src/public-reasoner.mjs";
function db(){
 const sql=new DatabaseSync(":memory:");sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 return {prepare(query){const st=sql.prepare(query);let args=[];const api={bind(...a){args=a;return api},async run(){return {meta:{changes:Number(st.run(...args).changes)}}},async first(){return st.get(...args)??null}};return api}};
}
const quote="Reward 12 USDC for approved data";
const execution={candidates:[{source:"githubissues",title:"Data task",id:"private-id",amountMention:true,explicitPermission:false,evidenceExcerpt:quote}]};
const brief=buildBrief("Test & Earn",execution);
const answer=JSON.stringify({ref:"C1",quote,step:"collect_evidence",credited:true,authorizedAction:true});
const limits=Object.fromEntries(["GROQ","GEMINI","OPENROUTER","CLOUDFLARE","AI_HORDE"].flatMap(p=>[[`AION_${p}_QUOTA_REVIEWED`,"yes"],[`AION_${p}_DAILY_LIMIT`,"24"],[`AION_${p}_MINUTE_LIMIT`,"4"]]));
const env=()=>({...limits,DB:db(),GROQ_API_KEY:"fake-key",GEMINI_API_KEY:"fake-key",OPENROUTER_API_KEY:"fake-key",AION_GROQ_FREE_VERIFIED:"true",AION_GEMINI_FREE_VERIFIED:"true",AION_OPENROUTER_FREE_VERIFIED:"true"});
test("allow only supplied evidence and known candidates and steps",()=>{
 for(const bad of ["", "{}",answer.replace("C1","C8"),answer.replace("Reward","Paid"),answer.replace("collect_evidence","execute")])assert.throws(()=>parseReview(bad,brief));
 const r=parseReview(answer,brief);assert.equal(r.step,"verify_permission");assert.equal(r.authorizedAction,false);assert.equal(r.credited,false);
 assert.equal(JSON.stringify(brief).includes("private-id"),false);
});
test("local guidance available for five roles, no provider needed",async()=>{
 assert.equal(new Set(Object.keys(specialists).map(a=>localReview(buildBrief(a,execution)).advice)).size,5);
 assert.equal((await poolReason({},"Test",[],0,{brief})).status,"local_fallback");
 assert.equal((await cloudCompute({},"Test",[],0,brief)).status,"disabled");
 assert.equal((await isolate(()=>Promise.reject(Error("secret")))).error,"provider_or_storage_error");
});
test("no candidate consumes no quota",async()=>{
 const empty=buildBrief("Test & Earn",{candidates:[]});
 assert.equal((await poolReason(env(),"Test",[],0,{brief:empty})).status,"no_candidates");
 assert.equal((await cloudCompute({},"Test",[],0,empty)).status,"no_candidates");
});
test("rate limit falls through to another approved provider only once",async()=>{
 const calls=[];const r=await poolReason({...env(),AION_OPENROUTER_FREE_VERIFIED:"true"},"Test",[],0,{brief,fetcher:async(url,opts)=>{
  calls.push(url);assert.ok(!opts.body.includes("fake-key"));
  return calls.length===1?new Response("",{status:429}):Response.json({choices:[{message:{content:answer}}]});
 }});
 assert.equal(r.provider,"openrouter");assert.equal(r.attempts[0].provider,"gemini");assert.equal(r.attempts[0].error,"HTTP 429");assert.equal(calls.length,2);assert.equal(r.status,"advice");
});
test("invalid answers stop after two attempts and preserve hourly reservations",async()=>{
 const e=env();let n=0;const fetcher=async()=>{n++;return Response.json({choices:[{message:{content:""}}]})};
 const r=await poolReason(e,"Test",[],0,{brief,fetcher});assert.equal(r.status,"unavailable");assert.equal(n,2);
 await poolReason(e,"Test",[],0,{brief,fetcher});assert.equal(n,2); // Both eligible legacy routes already hold hourly reservations.
});
test("specialists are opt-in, quota applies across model changes",async()=>{
 for(const agent of Object.keys(specialists)){
  const e={...limits,DB:db(),AION_CF_FREE_VERIFIED:"true",AION_CF_SPECIALISTS:"true",AI:{run:async model=>{assert.equal(model,specialists[agent]);return {response:answer}}}};
  assert.equal((await cloudCompute(e,agent,[],0,brief)).status,"advice");
  e.AION_CF_SPECIALISTS="false";assert.equal((await cloudCompute(e,agent,[],0,brief)).status,"quota_reserved");
 }
 const e={...limits,DB:db(),AION_CF_FREE_VERIFIED:"true",AI:{run:async model=>({response:model===specialists["Crypto Work"]?answer:""})}};
 assert.equal((await cloudCompute(e,"Test & Earn",[],0,brief)).status,"advice");
});
test("Horde auxiliary route never sends candidate details and rejects blank output",async()=>{
 const r=await publicReason({...limits,DB:db(),AION_HORDE_ENABLED:"true"},"Crypto Work",[{name:"github",data:quote}],async(url,opts)=>{
  assert.equal(opts.redirect,"manual");if(!opts.body)return Response.json({data:[{id:"sample"}]});
  assert.ok(!opts.body.includes(quote));return Response.json({choices:[{message:{content:" "}}]});
 });assert.equal(r.status,"invalid_response");
});
test("dashboard distinguishes configured routes without leaking keys",async()=>{
 const {providerStatus}=await import("../src/adviser.mjs");
 const routes=providerStatus({GROQ_API_KEY:"secret",AI:{run(){}}},"Crypto Work");
 assert.equal(routes[0].status,"free_plan_unverified");assert.equal(routes[1].status,"key_missing");
 assert.equal(JSON.stringify(routes).includes("secret"),false);
});

test("unreviewed provider cannot issue a paid or free request",async()=>{const e=env();delete e.AION_GROQ_QUOTA_REVIEWED;delete e.AION_GEMINI_QUOTA_REVIEWED;delete e.AION_OPENROUTER_QUOTA_REVIEWED;let calls=0;await poolReason(e,"Test",[],0,{brief,fetcher:async()=>{calls++;throw Error("unexpected")}});assert.equal(calls,0)});
