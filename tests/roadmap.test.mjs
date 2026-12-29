import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {meter,metered,nearLimit,usageSnapshot,saveUsage,FREE,USAGE_SCHEMA,DAILY_RUNS} from "../src/usage-meter.mjs";
import {findSkills,learnSkills,readSkills,chooseSearches,skillsSnapshot} from "../src/shared-skills.mjs";
import {updatePlan,openShare,planSnapshot} from "../src/day-plan.mjs";
import {acceptProposals,dailyReview,reviewsSnapshot} from "../src/system-review.mjs";
import {systemFacts} from "../src/system-facts.mjs";
import {roadmap} from "../src/roadmap.mjs";
import {miningBalance,miningVerdict} from "../src/mining-check.mjs";
import {savePublicLeads} from "../src/agent-discovery.mjs";
import {chooseAgent} from "../src/fleet-manager.mjs";
import {onRequestGet} from "../functions/api/roadmap.js";
import worker from "../src/worker.mjs";
import {saveFocus} from "../src/focus.mjs";
import {engineSpeed} from "../src/growth.mjs";
const now=Date.parse("2026-12-24T18:09:00Z"),min=60000,day=86400000,iso=t=>new Date(t).toISOString(),sqlTime=t=>iso(t).slice(0,19).replace("T"," ");
function find(DB,i,{agent="Crypto Work",query,repo="a/b",verdict="rejected",reasons=["no_reward"],at=now-day}){
 const t=at+i*min*10;
 if(query)DB.sql.prepare("INSERT OR IGNORE INTO agent_runs VALUES(?,?,?,?,'research_complete',?)").run("cron-"+Math.floor(t/300000)+agent,agent,iso(t-20000),iso(t+5000),JSON.stringify({targetedQuery:query}));
 DB.sql.prepare("INSERT INTO opportunities VALUES(?,?,?,?,'discovered',?)").run("github-issue:"+i,agent,"https://github.com/"+repo+"/issues/"+i,"T"+i,sqlTime(t));
 DB.sql.prepare("INSERT INTO opportunity_reviews VALUES(?,?,?,NULL,NULL,NULL,1,1,?,?)").run("github-issue:"+i,verdict,JSON.stringify(reasons),t,t);
}
test("the meter answers like D1 and counts a batch once",async()=>{
 const DB=database(),m=meter(DB);
 await m.batch([m.prepare("INSERT INTO opportunities(id,agent,source_url,title) VALUES(?,?,?,?)").bind("x","a","https://a.b/","t"),m.prepare("SELECT 1 n")]);
 assert.deepEqual({...await m.prepare("SELECT id,title FROM opportunities WHERE id=?").bind("x").first()},{id:"x",title:"t"});
 assert.equal(await m.prepare("SELECT title FROM opportunities").first("title"),"t");
 assert.equal(await m.prepare("SELECT title FROM opportunities WHERE id='no'").first(),null);
 assert.equal(m.used.queries,4);assert.equal(m.used.rows_written,1);
 await assert.rejects(metered({DB},"agents",async env=>{await env.DB.prepare("SELECT 1").all();throw Error("boom")},now),/boom/);
 await metered({DB},"agents",env=>env.DB.prepare("SELECT 1").all(),now);
 const u=await usageSnapshot(DB,now);
 assert.equal(u.jobs[0].runs,2);assert.equal(u.today.max_queries,2);
});
test("repeated searches stop near a daily allowance and start again the next day",async()=>{
 const DB=database();
 assert.equal(await nearLimit(DB,now),false);
 await saveUsage(DB,"pools",{queries:1,rows_read:FREE.rows_read*.81,rows_written:0},now);
 assert.equal(await nearLimit(DB,now),true);assert.equal(await nearLimit(DB,now+day),false);
});
test("the pause stops every clock, and a new choice starts them again",async t=>{
 const DB=database();let calls=0;
 t.mock.method(globalThis,"fetch",async()=>{calls++;return Response.json({items:[],hits:[],jobs:[]})});t.mock.method(console,"warn",()=>{});
 const crons=["*/5 * * * *","2,7,12,17,22,27,32,37,42,47,52,57 * * * *","* * * * *","3-59/5 * * * *","4-59/5 * * * *"];
 await saveFocus(DB,"paused");
 for(const cron of crons)await worker.scheduled({cron,scheduledTime:now+2*min},{DB,AION_SCHEDULER_ENABLED:"yes"});
 assert.equal(calls,0);
 await saveFocus(DB,"all");
 await worker.scheduled({cron:"* * * * *",scheduledTime:Math.floor(now/(60*min))*60*min+12*min},{DB});
 assert.ok(calls>0);
});
test("load is proven only by a whole day of every clock within the limit",async()=>{
 const today=Date.parse("2026-12-26T12:00:00Z"),state=async(jobs,most=40,mostToday=40)=>{
  const DB=database();DB.sql.exec(USAGE_SCHEMA);
  const add=(day,job,runs,max)=>DB.sql.prepare("INSERT INTO usage_daily VALUES(?,?,?,1,?,1,1)").run(day,job,runs,max);
  for(const [job,runs] of Object.entries(jobs))add("2026-12-25",job,runs,most);
  add("2026-12-26","agents",9,mostToday);
  return roadmap({day:"2026-12-26",skills:[],plan:{today:[]},usage:await usageSnapshot(DB,today)})[15].state;
 };
 assert.equal(await state(DAILY_RUNS),"on");
 assert.equal(await state({}),"partial");assert.equal(await state({dashboard:9000}),"partial");
 assert.equal(await state({...DAILY_RUNS,executor:200,dashboard:9000}),"partial");
 assert.equal(await state(DAILY_RUNS,54),"partial");assert.equal(await state(DAILY_RUNS,40,52),"partial");
});
test("the token's points are paused, not waiting for Master",()=>{
 const points=roadmap({day:"2026-12-26",skills:[],plan:{today:[]},usage:{today:null,days:[]}});
 for(const n of [25,26])assert.deepEqual([points[n-1].state,points[n-1].next],["paused",null]);
});
test("engine speed counts answers, typical time and the most frequent failure",async()=>{
 const DB=database(),attempt=(provider,status,elapsedMs,error)=>({provider,status,elapsedMs,error});
 const add=(id,at,attempts)=>DB.sql.prepare("INSERT INTO agent_runs VALUES(?,'Crypto Work',?,?,'research_complete',?)").run(id,iso(at),iso(at),JSON.stringify({optional:{freeReason:{attempts}}}));
 for(let i=1;i<=20;i++)add("a"+i,now-i*min,[attempt("groq","advice",i*100),attempt("kilo","unavailable",9000,"empty_response")]);
 add("old",now-2*day,[attempt("groq","advice",99999)]);
 assert.deepEqual(await engineSpeed(DB,now),[{engine:"groq",calls:20,answered:20,median:1000,slow:1900,error:null},{engine:"kilo",calls:20,answered:0,median:null,slow:null,error:"empty_response"}]);
});
test("near a daily allowance the main clock searches nothing, and still closes interrupted runs",async t=>{
 const DB=database();let calls=0;
 t.mock.method(globalThis,"fetch",async()=>{calls++;return Response.json({items:[]})});t.mock.method(console,"warn",()=>{});
 DB.sql.prepare("INSERT INTO agent_runs VALUES('cron-1','Crypto Work',?,NULL,'running','x')").run(iso(Date.now()-3600000));
 await saveUsage(DB,"agents",{queries:1,rows_read:FREE.rows_read*.81,rows_written:0},now);
 await worker.scheduled({cron:"*/5 * * * *",scheduledTime:now},{DB});
 assert.equal(calls,0);
 const runs=DB.sql.prepare("SELECT id,status FROM agent_runs").all();
 assert.equal(runs.length,1);assert.notEqual(runs[0].status,"running");
});
test("rules are learned from rejected posts only after they foresaw later ones",()=>{
 const row=(i,verdict="rejected",reasons='["mirror"]')=>({agent:"A",source_url:"https://github.com/Spam/Board/issues/"+i,verdict,reasons,at:now-day+i,query:"q"+i});
 assert.equal(findSkills([1,2].map(i=>row(i)),now).skills.length,0);
 assert.equal(findSkills([1,2,3,4].map(i=>row(i)),now).skills[0].status,"trial");
 const many=findSkills([1,2,3,4,5,6,7,8].map(i=>row(i)),now);
 assert.deepEqual(many.tests.avoid_repo,{right:5,made:5});assert.equal(many.skills[0].status,"active");assert.equal(many.skills[0].subject,"spam/board");
 const other=i=>({...row(i),source_url:"https://github.com/other/repo/issues/"+i}),state=k=>findSkills([1,2,3,4,5,6,7,8].map(i=>row(i)).concat(Array.from({length:k},(_,i)=>other(20+i))),now).skills.find(s=>s.subject==="other/repo").status;
 assert.deepEqual([state(3),state(4),state(5)],["trial","trial","active"],"a source is judged on its own later outcomes");
 assert.equal(findSkills([1,2,3,4,5,6,7].map(i=>row(i)).concat(row(8,"eligible")),now).skills.length,0,"one good offer clears a repository");
 for(const reasons of ['["your_choice"]','["your_repo"]','["closed"]'])assert.equal(findSkills([1,2,3,4,5,6,7,8].map(i=>row(i,"rejected",reasons)),now).skills.length,0,reasons);
 assert.equal(findSkills([1,2,3,4,5,6,7,8].map(i=>row(i)),now+20*day).skills.length,0,"old evidence expires");
});
test("a good search reaches the other agents, useless ones and fake boards are left out",async()=>{
 const DB=database();
 for(let i=0;i<6;i++)find(DB,i,{query:"bounty reward USDC",repo:"u"+i+"/x"});
 for(let i=6;i<12;i++)find(DB,i,{query:"paid bounty documentation",repo:"spam/board"});
 for(let i=12;i<16;i++)find(DB,i,{agent:"Test & Earn",query:"paid software testing bounty",repo:"warp/speed",verdict:"needs_human",reasons:["agents_not_authorized"]});
 for(let i=16;i<20;i++)find(DB,i,{query:"q"+i,repo:"spam/board"});
 const first=await learnSkills(DB,now);
 assert.ok(first.changed.length>=4);
 let s=await readSkills(DB);
 assert.deepEqual(s.good,["paid software testing bounty"]);assert.ok(s.avoid.has("spam/board"));assert.ok(!s.avoid.has("warp/speed"));
 assert.deepEqual(chooseSearches({...s,weak:new Set(["bad"])},["bad","own"]),["own","paid software testing bounty"]);
 // Borrowed searches alternate with the agent's own ones.
 const kit={good:["shared"],weak:new Set(),avoid:new Set()};
 assert.deepEqual(chooseSearches(kit,["own"],["pool search","shared","own"]),["own"]);
 assert.deepEqual(chooseSearches(kit,["own"],["pool search","own","shared"]),["own","shared"]);
 assert.deepEqual(chooseSearches(kit,["shared","own"],["shared"]),["shared","own"],"its own search is never held back");
 assert.deepEqual(chooseSearches({good:[],weak:new Set(["bad"]),avoid:new Set()},["bad"]),["bad"]);
 const issue=(id,repo)=>({id,title:"Bounty 50 USDC for tests",html_url:"https://github.com/"+repo+"/issues/"+id,state:"open",labels:[],body:"Reward 50 USDC"});
 const saved=await savePublicLeads(DB,"Survey Agent",[{name:"githubissues",data:{items:[issue(900,"Spam/Board"),issue(901,"fine/repo")]}}],s.avoid);
 assert.equal(saved.avoided,1);assert.equal(saved.unverifiedLeads,1);
 // Another agent tries the shared search: the use is recorded; the same evidence does not make a new version.
 DB.sql.prepare("INSERT INTO agent_runs VALUES('cron-9','Survey Agent',?,?,'research_complete',?)").run(iso(now+min),iso(now+2*min),JSON.stringify({targetedQuery:"paid software testing bounty"}));
 await learnSkills(DB,now+3600000);
 const good=(await skillsSnapshot(DB)).find(x=>x.kind==="good_search");
 assert.deepEqual([good.uses,good.used_by,good.version,good.status],[1,["Survey Agent"],1,"trial"]);
 find(DB,21,{agent:"Survey Agent",query:"paid software testing bounty",repo:"new/offer",verdict:"eligible",reasons:["all_checks_passed"],at:now+3700000-210*min});
 await learnSkills(DB,now+2*3600000);
 assert.equal((await skillsSnapshot(DB)).find(x=>x.kind==="good_search").status,"active","confirmed by a second agent");
});
test("the plan has one owner per goal, passes on late work and learns from yesterday",async()=>{
 const DB=database(),from=Date.parse("2026-12-24T00:00:00Z"),pool=(url,agent,at)=>DB.sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,checked_by,checked_at) VALUES(?,?,?,?,?,?,?)").run(url,"t","s",agent,at,agent,at);
 for(let i=0;i<10;i++)for(const a of ["Crypto Work","Survey Agent"])pool("https://y"+i+a[0]+".it/",a,from-3600000-i);
 assert.equal((await updatePlan(DB,"all",from+9*min)).goals,15);
 assert.equal((await planSnapshot(DB,from+9*min)).today.find(g=>g.agent==="Crypto Work"&&g.kind==="pools_checked").target,11);
 for(let i=0;i<12;i++)pool("https://t"+i+".it/","Survey Agent",from+3600000+i);
 const r=await updatePlan(DB,"all",from+13*3600000);
 assert.deepEqual(r.moved.find(m=>m.kind==="pools_checked"&&m.from==="Crypto Work"),{kind:"pools_checked",from:"Crypto Work",to:"Survey Agent",amount:11});
 assert.equal((await updatePlan(DB,"all",from+14*3600000)).moved.length,0,"work is passed on once");
 const open=await openShare(DB,from+14*3600000);
 assert.ok(open.get("Crypto Work")>open.get("Survey Agent"));
 const jobs=[["Crypto Work"],["Survey Agent"]],rows=jobs.map(([agent])=>({agent,status:"research_complete",started_at:iso(now-10*min)}));
 assert.equal(chooseAgent(jobs,rows,[],null,now,1,new Map([["Crypto Work",1]])).selected,"Crypto Work");
 await updatePlan(DB,"pools",from+day+9*min);
 const next=await planSnapshot(DB,from+day+9*min);
 assert.ok(next.past.goals===15&&next.today.length===10);
 assert.equal(next.today.find(g=>g.agent==="Survey Agent"&&g.kind==="pools_checked").target,14,"12 done yesterday, plus a tenth");
});
test("a proposal needs a real measurement and stays inside Master's rules",async()=>{
 const metrics={cicli_falliti_24h:4,opportunita_idonee:7},p=(x={})=>({misura:"cicli_falliti_24h",valore:4,direzione:"giu",problema:"Quattro cicli falliti",azione:"Aumentare l'attesa dopo un errore",verifica:"Meno cicli falliti",...x});
 assert.equal(acceptProposals({proposte:[p()]},metrics).kept[0].wants,"down");
 for(const bad of [p({valore:9}),p({misura:"inventata"}),p({valore:null}),p({azione:"Passare a un abbonamento"}),p({verifica:""})])assert.deepEqual(acceptProposals({proposte:[bad]},metrics),{kept:[],dropped:1});
 assert.deepEqual(acceptProposals(null,metrics),{kept:[],dropped:0});
 const DB=database(),env={DB},engines=async()=>({status:"ready",providers:[],left:{}});let calls=0;
 const work=async task=>{calls++;assert.match(task,/pagamenti_verificati/);return {status:"reviewed_proposal",final:JSON.stringify({proposte:[p({misura:"pagamenti_verificati",valore:0,direzione:"su"})]}),trace:[{role:"solver",status:"ok",provider:"groq:x"},{role:"critic",status:"ok",provider:"cloudflare:y"}]}};
 assert.equal((await dailyReview(env,Date.parse("2026-12-24T02:09:00Z"),{engines,work})).status,"later");
 assert.equal((await dailyReview(env,now,{engines,work})).status,"done");
 assert.equal((await dailyReview(env,now+3600000,{engines,work})).status,"already_done");assert.equal(calls,1);
 const [review]=await reviewsSnapshot(DB,await systemFacts(DB,now));
 assert.deepEqual(review.engines,["groq","cloudflare"]);assert.equal(review.proposals[0].now,0);
 const failing=database(),none=()=>dailyReview({DB:failing},now,{engines,work:async()=>({status:"unavailable",trace:[]})});
 for(let i=0;i<3;i++)assert.equal((await none()).status,"failed");
 assert.equal((await none()).status,"already_done","three tries a day at most");
});
test("an empty registry never shows a measured point as working, nor an income",async()=>{
 const points=roadmap(await systemFacts(database(),now));
 assert.equal(points.length,30);assert.deepEqual(points.map(p=>p.n),Array.from({length:30},(_,i)=>i+1));
 assert.deepEqual(points.filter(p=>p.state==="on").map(p=>p.n),[13,20,22,24]);
 assert.equal(points[26].state,"partial");assert.match(points[26].text,/Non è ancora entrato nulla/);
 for(const p of points)assert.doesNotMatch(p.text+p.next,/undefined|NaN/,p.title);
 assert.deepEqual(["critica","alta","media","permanente"].map(u=>points.filter(p=>p.urgency===u).length),[6,21,2,1]);
});
test("the roadmap is private",async()=>{
 const DB=database(),call=token=>onRequestGet({env:{DB,AION_VIEW_TOKEN:"secret"},request:new Request("https://a.b/api/roadmap",{headers:token?{Authorization:"Bearer "+token}:{}})});
 assert.equal((await call()).status,401);assert.equal((await call("no")).status,401);
 const r=await call("secret");assert.equal(r.status,200);assert.equal((await r.json()).points.length,30);
});
test("mining at home costs more than it earns, and the break-even price is explicit",()=>{
 for(const x of miningVerdict())assert.ok(x.net<0&&x.breakEven<.285);
 assert.ok(miningVerdict(0).every(x=>x.net>0));
 assert.deepEqual(miningBalance({rate:1,watts:1000,income:24},.5),{earned:24,power:12,net:12,breakEven:1});
});

