import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {listUrls,openJobs,rewardOf,scoutJobs,SCOUT_MINUTES} from "../src/work-scout.mjs";
import {placesCycle,placesSnapshot,PLACE_MINUTES,PLACES_SCHEMA} from "../src/work-places.mjs";
import {LEARNING_MINUTE,REVIEW_MINUTE} from "../src/worker.mjs";
import {CARE_MINUTE} from "../src/self-care.mjs";
const now=Date.parse("2026-12-25T10:04:00Z"),hour=3600000;
test("the list of jobs is looked for where the site's own documents say, and nowhere else",()=>{
 const doc="Base URL: https://api.jobs.ai/v1\nGET /tasks - open tasks\nPOST /tasks/{id}/claim\nSee https://jobs.ai/blog/jobs, https://evil.com/api/tasks and https://jobs.ai/api/tasks/{id}.";
 const urls=listUrls("www.jobs.ai",[doc]);
 assert.equal(urls[0],"https://api.jobs.ai/v1/tasks");
 for(const u of urls)assert.match(u,/^https:\/\/(?:www\.|api\.)?jobs\.ai\/[^{}]*$/);
 // Two projects on the same hosting are two owners.
 assert.ok(!listUrls("a.workers.dev",["https://api.workers.dev/api/tasks https://b.workers.dev/api/tasks"]).some(u=>!u.startsWith("https://a.workers.dev/")));
 for(const u of ["https://127.0.0.1/api/tasks","http://jobs.ai/api/tasks","https://jobs.ai:8443/api/tasks"])assert.ok(!listUrls("jobs.ai",[u]).includes(u));
});
test("only open jobs that pay money count, once each",()=>{
 const job=(x={})=>({title:"Read 20 pages",status:"open",reward:"5",currency:"USDC",...x});
 assert.deepEqual(openJobs({data:{tasks:[job()]}},now),{open:1,sample:"Read 20 pages",reward:"5 USDC"});
 for(const x of [{status:"completed"},{status:"IN_REVIEW"},{status:"unknown_state"},{status:3},{deadlineAt:"2026-12-24T00:00:00Z"},{reward:"100 credits",currency:undefined},{status:"in_progress"},{reward:0},{reward:null},{currency:"credits"},{funded:false},{deadline:"2026-12-24T00:00:00Z"},{deadline:1798000000},{title:"Test job"},{title:"Example job"},{title:"Third controlled test listing by account C"},{network:"base-sepolia"},{is_test:true}])
  assert.equal(openJobs([job(x)],now).open,0,JSON.stringify(x));
 assert.equal(openJobs([job(),job(),job({title:"Another"})],now).open,2);
 for(const x of [{status:"OPEN"},{status:"open_for_bids"},{status:undefined},{deadlineAt:"2026-12-26T00:00:00Z"}])assert.equal(openJobs([job(x)],now).open,1,JSON.stringify(x));
 assert.equal(openJobs({tasks:[]},now).open,0);
 assert.equal(openJobs({endpoints:[{name:"list"}],version:1},now),null);assert.equal(openJobs("x",now),null);
 assert.equal(rewardOf({budget:{amount:2.5,currency:"USD"}}),"2.5 USD");assert.equal(rewardOf({reward_usdc:"0.03"}),"0.03 USDC");assert.equal(rewardOf({price:"$10"}),"$10");assert.equal(rewardOf({reward:"10000"}),"10000 (valuta non indicata)");
 assert.equal(openJobs([job({title:"Test the login page"}),job({title:"test 2"})],now).open,1,"testing a page is real work");assert.equal(openJobs([job({status:"closed"})],now).sample,"Read 20 pages");
 assert.equal(rewardOf({payout_address:"0x12",title:"x"}),null);
});
test("places are read in turn without sending anything, and the list found is remembered",async()=>{
 const DB=database();await DB.batch(PLACES_SCHEMA.map(s=>DB.prepare(s)));
 for(const [i,h] of ["a.example.com","b.example.org","c.example.net"].entries())DB.sql.prepare("INSERT INTO work_places(host,title,origin,found_at,verdict,next_check_at) VALUES(?,?,'q1',?,'promising',9e15)").run(h,h,i);
 let calls=[];const fetcher=async(url,o)=>{
  calls.push(url);assert.ok(!o.method&&!o.body&&!o.headers.Authorization);
  if(url==="https://a.example.com/skill.md")return new Response("GET /api/bounties lists the work");
  if(url==="https://a.example.com/api/bounties")return Response.json([{title:"Write tests",status:"open",bounty:12,currency:"USDC"}]);
  if(url==="https://b.example.org/api/tasks")return new Response("<html>app</html>");
  return new Response("no",{status:404});
 };
 assert.deepEqual(await scoutJobs(DB,{fetcher,now,places:2}),{read:2,withJobs:1});
 assert.ok(calls.length<=22);
 const row=h=>DB.sql.prepare("SELECT * FROM work_place_jobs WHERE host=?").get(h);
 assert.equal(row("a.example.com").open_jobs,1);assert.equal(row("a.example.com").reward,"12 USDC");
 assert.equal(row("b.example.org").open_jobs,null);assert.equal(row("b.example.org").misses,1);
 assert.equal((await scoutJobs(DB,{fetcher,now})).read,1,"then the place still waiting");
 // The one job is within the skills only if the site wants a free key: this one does not say what it takes.
 assert.deepEqual({...DB.sql.prepare("SELECT title,verdict,reason,site_need FROM place_jobs").get()},{title:"Write tests",verdict:"not_doable",reason:"site_unknown",site_need:"unknown"});
 calls=[];await scoutJobs(DB,{fetcher,now:now+7*hour});
 assert.deepEqual(calls,["https://a.example.com/api/bounties"]);
 const s=await placesSnapshot(DB);
 assert.equal(s.rows[0].host,"a.example.com");assert.equal(s.rows[0].open_jobs,1);assert.deepEqual({...s.scouted},{checked:3,readable:1,with_jobs:1});
 // The words that led to a site with open jobs weigh more; the query runs on the real tables.
 assert.equal((await placesCycle({DB},{fetcher:async()=>Response.json({results:[]}),now:now+8*hour,enough:99})).status,"ok");
});
test("every reserved minute of the hour has one owner",()=>{
 const all=[...PLACE_MINUTES,...SCOUT_MINUTES,LEARNING_MINUTE,REVIEW_MINUTE,CARE_MINUTE];
 assert.equal(new Set(all).size,all.length);
});
