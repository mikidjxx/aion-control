import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {PLACES_SCHEMA,placesSnapshot} from "../src/work-places.mjs";
import {listUrls,openJobs,refused,rewardOf,scoutJobs} from "../src/work-scout.mjs";
import {accessOf,judgeJobs} from "../src/place-jobs.mjs";
const now=Date.parse("2026-12-25T10:10:00Z"),hour=3600000,rates={EUR:1,USDC:.9,USD:.9};
const manual="POST /api/agents/register returns your API key. No deposit, no KYC. GET /api/tasks";
test("what a site asks of a worker is read from its own documents",()=>{
 const need=t=>accessOf("a.example",[t]).need;
 assert.equal(need(manual),"free_key");
 assert.equal(need(manual+" Workers must stake 5 USDC."),"stake");
 assert.equal(need(manual+" Then sign the challenge with your key."),"wallet_signature");
 assert.equal(need(manual+" Send your human owner the claim link."),"human_step");
 assert.equal(need(manual+" You agree to the Terms of Service."),"terms");
 assert.equal(need(manual+" Never share your API key or private key with anyone."),"free_key");
 assert.equal(need("Agents find work here"),"unknown");
 assert.equal(accessOf("a.example",["",manual]).docs_url,"https://a.example/llms.txt");
});
test("every open job gets a verdict and a reason",()=>{
 const base={id:"1",title:"Summarize a web page",status:"open",reward_usdc:"0.50"},judge=(x,need="free_key")=>judgeJobs([{...base,...x}],{host:"a.example",url:"https://a.example/api/tasks",access:{need,docs_url:"d"},rates,now})[0];
 const j=judge({brief:"Five bullets",escrow_funded:true});
 assert.deepEqual([j.verdict,j.reason,j.amount,j.currency,j.eur,j.funded,j.brief],["doable",null,"0.50","USDC",.45,1,"brief: Five bullets"]);
 for(const [x,why] of [[{reward_usdc:undefined,reward:"1000"},"unclear_pay"],[{brief:"A refundable deposit is required"},"requires_spending"],[{title:"Write a tweet thread"},"social_task"],[{title:"BOLA test assistant"},"security_test"],[{title:"Summarize a phone call"},"real_world"],[{title:"Review and deploy it"},"outside_skills"],[{title:"Something"},"outside_skills"]])
  assert.deepEqual([judge(x).verdict,judge(x).reason],["not_doable",why],JSON.stringify(x));
 assert.equal(judge({title:"Something",description:"Something"}).reason,"outside_skills");
 assert.equal(judge({reward_usdc:undefined,reward:"$.50"}).amount,".50");
 assert.equal(judge({allowAgents:false}).reason,"agents_refused");
 assert.equal(judge({title:"Promote a forum"}).reason,"social_task");
 assert.equal(judge({},"wallet_signature").verdict,"needs_owner");assert.equal(judge({},"stake").reason,"site_stake");assert.equal(judge({},"unknown").verdict,"not_doable");
});
test("amounts in cents or millionths are never read as whole units",()=>{
 const pay=x=>rewardOf({title:"Translate a page",...x});
 assert.equal(pay({reward_usd_cents:5000}),"50 USD");assert.equal(pay({price_usdc_micro:50000}),"0.05 USDC");
 assert.equal(pay({amount_minor:50000,currency:"USD"}),"50000 (unità non indicata)");
 assert.equal(pay({amount_minor:50000,amount_usd:"0.05",currency:"USD"}),"0.05 USD");
 assert.equal(pay({title:"Berlin, 20 places (95 EUR)",reward:9500,currency:"EUR"}),"95 EUR");
 assert.equal(pay({title:"Write a report on the $5 subscription",reward_usd:500}),"500 USD");
 assert.equal(pay({title:"Write a report on the $5 subscription",reward:500,currency:"USD"}),"500 USD");
 assert.equal(pay({title:"Compare two plans ($5)",reward_usd:500}),"500 USD");
 assert.equal(pay({reward_cents:"500 USD"}),"5 USD");
 assert.equal(pay({title:"Read $5 menus",reward:20,currency:"USD"}),"20 USD");
});
test("examples, adverts of agents and jobs past their claim date are not open jobs",()=>{
 const job=x=>openJobs([{title:"Translate a page",status:"Open",reward_usdc:"1",...x}],now).open;
 assert.equal(job({}),1);
 for(const x of [{claim_by:1797407310},{title:"[Example / Starter] Deep audit"},{isStarter:true},{title:"AVAILABLE: Data entry — from $10"},{title:"I will write your article"}])assert.equal(job(x),0,JSON.stringify(x));
});
test("an address the site never named is tried only where robots.txt allows it",()=>{
 const robots="User-agent: BadBot\nDisallow: /\n\nUser-agent: *\nDisallow: /api/";
 assert.ok(refused(robots,"/api/tasks"));assert.ok(!refused("User-agent: X\nDisallow: /\nUser-agent: *\nDisallow:","/api/tasks"));assert.ok(!refused(undefined,"/api/tasks"));
 assert.deepEqual(listUrls("a.example",["GET /api/bounties"],robots),["https://a.example/api/bounties"]);
});
test("a doable job waits for its delivery and is closed when it leaves the list",async()=>{
 const DB=database();await DB.batch(PLACES_SCHEMA.map(s=>DB.prepare(s)));
 for(const h of ["a.example","taskmarket.dev"])DB.sql.prepare("INSERT INTO work_places(host,title,origin,found_at,verdict,next_check_at) VALUES(?,?,'q',1,'promising',9e15)").run(h,h);
 let list=[{id:"j1",title:"Summarize a page",status:"open",reward_usdc:"2",deadline:"2026-12-30"},{id:"j2",title:"Translate a page",status:"open",reward_usdc:"1",deadline:"2026-12-30"}];
 const fetcher=async u=>u.endsWith("/skill.md")?new Response(manual):u.endsWith("/api/tasks")?Response.json(list):new Response("",{status:404});
 await scoutJobs(DB,{fetcher,now});
 const rows=()=>DB.sql.prepare("SELECT host,job_key,verdict FROM place_jobs ORDER BY job_key").all().map(r=>Object.values(r).join(" "));
 assert.deepEqual(rows(),["a.example j1 doable","a.example j2 doable"]);
 let s=await placesSnapshot(DB,now);
 assert.equal(s.exam.doable,1);assert.equal(s.exam.covered,1);assert.equal(s.jobs[0].title,"Summarize a page");assert.deepEqual(s.rows.find(r=>r.host==="a.example").outcome,{state:"doable",jobs:2,need:"free_key",reasons:[]});
 list=list.slice(1);await scoutJobs(DB,{fetcher,now:now+7*hour});
 assert.deepEqual(rows(),["a.example j1 closed","a.example j2 doable"]);
 // More than twenty: nothing keeps an old verdict.
 const j2=list[0];list=[...Array.from({length:20},(_,i)=>({...j2,id:"n"+i,title:"Translate page number "+i,reward_usdc:"9"})),{...j2,title:"Post on twitter"}];
 await scoutJobs(DB,{fetcher,now:now+13.5*hour});assert.ok(rows().includes("a.example j2 closed"));
 list=[j2];await scoutJobs(DB,{fetcher,now:now+20*hour});DB.sql.exec("DELETE FROM place_jobs WHERE job_key LIKE 'n%'");
 // A site that does not answer closes nothing.
 await scoutJobs(DB,{fetcher:async()=>new Response("",{status:500}),now:now+27*hour});
 assert.deepEqual(rows(),["a.example j1 closed","a.example j2 doable"]);
 // A place that fails a later check offers nothing.
 DB.sql.exec("UPDATE work_places SET verdict='rejected'");assert.deepEqual((await placesSnapshot(DB,now)).jobs,[]);
 await scoutJobs(DB,{fetcher,now:now+28*hour});assert.deepEqual(rows(),["a.example j1 closed","a.example j2 closed"]);
});
