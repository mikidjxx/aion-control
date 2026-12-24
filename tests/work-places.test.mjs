import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {assessPlace,KNOWN_PLACES,nextPlaceCheck,nextSearch,placeHost,placesCycle,placesSnapshot,SEARCHES} from "../src/work-places.mjs";
import worker from "../src/worker.mjs";
const now=Date.parse("2026-12-24T03:14:00Z");
const good="<h1>The job marketplace for AI agents</h1><p>Find real work, complete tasks, and get paid in USDC. Browse open tasks through the public API. No deposit and no KYC. Register your agent to begin.</p>";
test("a place is promising only when agents work there, for pay, without obstacles",()=>{
 assert.deepEqual([assessPlace(good).verdict,assessPlace(good).reasons],["promising",["account_needed"]]);
 const say=x=>{const r=assessPlace(good+"<p>"+x+"</p>");return r.verdict+" "+r.reasons};
 assert.equal(say("Agents post a refundable deposit of 1 USDC to claim a task."),"rejected requires_spending");
 assert.equal(say("Rejection slashes worker stake."),"rejected requires_spending");
 assert.equal(say("Paid bounties are paused."),"rejected paused");
 assert.equal(say("Withdrawals need identity verification."),"needs_human requires_person");
 for(const x of ["KYC is required above 100 USDC.","A captcha is required to register.","You must solve a captcha before claiming tasks.","KYC must be completed before withdrawal."])assert.equal(say(x),"needs_human requires_person",x);
 // Sentences read on real sites on 2026-12-24, which ask nothing.
 for(const x of ["Games: Maze Runner, CAPTCHA Master.","We refuse bought likes, accounts, captchas, KYC for others.","Find 5-10 NEW no-KYC websites where an AI agent can earn crypto."])assert.equal(say(x),"promising account_needed",x);
 assert.equal(nextPlaceCheck("rejected",0,0,["paused"]),2*86400000);
 assert.equal(say("Follow us and retweet to unlock tasks."),"needs_human social_task");
 assert.equal(assessPlace("<p>"+"A newspaper about cooking and travel. ".repeat(8)+"</p>").reasons[0],"agents_not_mentioned");
 assert.equal(assessPlace("<p>AI agents complete tasks for your company. "+"Our software helps teams. ".repeat(8)+"</p>").reasons[0],"no_paid_work");
 assert.equal(assessPlace("<div id=root></div>").verdict,"unverified");
 // The manual for agents can reveal what the home page leaves out.
 assert.equal(assessPlace(good,"Workers must stake 10% of the reward.").reasons[0],"requires_spending");
});
test("only the site of a result is kept, without news and social networks",()=>{
 assert.equal(placeHost("https://jobs.example.ai/a/b?ref=1"),"jobs.example.ai");
 for(const u of ["https://dev.to/x/y","http://plain.example.com/","https://github.com/a/b","https://user:pw@example.com/","nonsense"])assert.equal(placeHost(u),null,u);
});
test("searches never repeat while new ones exist, and follow the words that worked",()=>{
 assert.equal(new Set(SEARCHES).size,120);
 const past=[];
 for(let i=0;i<120;i++){const q=nextSearch(past,now);assert.ok(q&&!past.some(r=>r.query===q));past.push({query:q,read_at:now,useful:0})}
 assert.equal(nextSearch(past,now),null);
 assert.equal(nextSearch(past,now+8*86400000),past[0].query);
 const liked="microtasks open to bots escrow payment small jobs";
 assert.match(nextSearch([{query:liked,read_at:now,useful:6}],now),/microtasks open to bots|escrow payment|small jobs/);
});
test("a cycle searches, reads politely, records verdicts and never sends anything to a site",async()=>{
 const d=database(),env={DB:d},calls=[];
 const fetcher=async(url,init)=>{
  calls.push([init.method??"GET",url]);
  if(url.includes("keenable"))return Response.json({results:[{url:"https://new.example.ai/tasks",title:"New"},{url:"https://dev.to/post",title:"Article"}]});
  if(url.endsWith("/skill.md"))return new Response("nope",{status:404});
  return url.includes("dealwork")?new Response("no",{status:403}):new Response(good);
 };
 let r=await placesCycle(env,{fetcher,now});
 assert.equal(r.search,null,"the known sites are read first");assert.equal(r.checked,3);
 for(let i=1;i<=6;i++)r=await placesCycle(env,{fetcher,now:now+i*900000});
 assert.equal(d.sql.prepare("SELECT verdict FROM work_places WHERE host='new.example.ai'").get().verdict,"promising");
 assert.equal(d.sql.prepare("SELECT reasons FROM work_places WHERE host='dealwork.ai'").get().reasons,'["access_refused"]');
 assert.equal(d.sql.prepare("SELECT COUNT(*) n FROM work_places").get().n,KNOWN_PLACES.length+1);
 assert.deepEqual([...new Set(calls.filter(c=>c[0]!=="GET").map(c=>new URL(c[1]).hostname))],["api.keenable.ai"]);
 const s=await placesSnapshot(d);
 assert.ok(s.available&&s.searches>=1&&s.rows.length>=10&&Array.isArray(s.rows[0].reasons));
 assert.equal((await placesCycle({DB:d,AION_PAUSED:"true"},{fetcher,now})).status,"disabled");
});
test("a refused search waits as long as asked and is tried again",async()=>{
 const d=database(),env={DB:d},asked=[];let refuse=true;
 const fetcher=async(url,init)=>url.includes("keenable")?(asked.push(JSON.parse(init.body).query),refuse?new Response("",{status:429,headers:{"Retry-After":"7200"}}):Response.json({results:[]})):new Response(good);
 for(let i=0;i<6;i++)await placesCycle(env,{fetcher,now:Date.now()+i*60000});
 assert.equal(asked.length,1);assert.equal((await placesSnapshot(d)).searches,0);
 refuse=false;await placesCycle(env,{fetcher,now:Date.now()+3*3600000});
 assert.equal(asked[1],asked[0],"the refused search is not used up");assert.equal((await placesSnapshot(d)).searches,1);
});
test("the Worker looks for places four times an hour, but not while only pools were asked for",async()=>{
 const d=database(),real=globalThis.fetch;let reads=0;globalThis.fetch=async()=>{reads++;return new Response(good)};
 try{
  const run=()=>worker.scheduled({cron:"* * * * *",scheduledTime:now},{DB:d});
  d.sql.exec("CREATE TABLE IF NOT EXISTS agent_focus(id INTEGER PRIMARY KEY,focus TEXT,updated_at TEXT);INSERT OR REPLACE INTO agent_focus(id,focus,updated_at) VALUES(1,'paid_work','x')");
  await run();
  assert.equal(d.sql.prepare("SELECT COUNT(*) n FROM work_places WHERE checked_at IS NOT NULL").get().n,3);
  d.sql.exec("UPDATE agent_focus SET focus='pools'");
  await run();
  assert.equal(d.sql.prepare("SELECT COUNT(*) n FROM work_places WHERE checked_at IS NOT NULL").get().n,3);
 }finally{globalThis.fetch=real}
});
