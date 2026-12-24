import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {assessIssue,assessMarketJob,money,rejectByTitle,reviewOpportunities,reviewSnapshot,issueSearch,PLATFORMS} from "../src/opportunity-eligibility.mjs";
const now=Date.parse("2026-12-23T23:00:00Z");
function db(){
 const sql=new DatabaseSync(":memory:");
 for(const f of ["../schema.sql","../migrations/0002_task_telemetry.sql","../migrations/0007_opportunity_reviews.sql"])sql.exec(readFileSync(new URL(f,import.meta.url),"utf8"));
 return {sql,prepare(query){const st=sql.prepare(query);let args=[];const api={bind(...a){assert.ok(a.length<=100);args=a;return api},async run(){return {meta:st.run(...args)}},async first(){return st.get(...args)??null},async all(){return {results:st.all(...args)}}};return api},
  async batch(list){const out=[];for(const s of list)out.push(await s.run());return out}};
}
const add=(d,id,title,url="https://github.com/acme/app/issues/1",status="discovered")=>d.sql.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").run(id,"Test & Earn",url,title,status);
const status=(d,id)=>d.sql.prepare("SELECT status FROM opportunities WHERE id=?").get(id).status;
const issue=x=>({id:1,state:"open",author_association:"OWNER",html_url:"https://github.com/acme/app/issues/1",title:"[Bounty] Translate the documentation - 50 USDC",body:"AI agents are welcome.",labels:[],...x});
const reasons=x=>assessIssue(issue(x),now).reasons;
const job={id:"P1",title:"Identify 20 companies (J08 round 1)",status:"open",closes:"2026-12-31",remaining_usdc:0.045,items_open:15};
test("an open, funded, agent-friendly documentation task is eligible",()=>{
 assert.deepEqual(assessIssue(issue(),now),{verdict:"eligible",reasons:["all_checks_passed"],reward:{minor:50000000,currency:"USDC",decimals:6,fixed:true}});
});
test("work that is not an open paid offer is rejected with its reason",()=>{
 assert.deepEqual(reasons({state:"closed"}),["closed"]);
 assert.deepEqual(reasons({body:"Deadline: 2026-12-01"}),["expired"]);
 assert.deepEqual(reasons({assignees:[{login:"x"}]}),["assigned"]);
 assert.deepEqual(reasons({title:"[BOUNTY][Docs] German README — US$100 proposal"}),["proposal"]);
 assert.deepEqual(reasons({body:"Would you consider a **US$50 documentation bounty** for this?"}),["proposal"]);
 assert.deepEqual(reasons({title:"Bounty: docs",body:"**Reward:** 450K $FNDRY"}),["no_reward"]);
 assert.deepEqual(reasons({title:"Bounty docs",body:"Bounty: $0"}),["no_reward"]);
 assert.deepEqual(reasons({body:"AI agents are welcome. Requires a refundable deposit."}),["requires_spending"]);
 assert.equal(rejectByTitle("[Bounty] [BOUNTY $925] a/b#4433 — [Bounty] Bounty W1-1"),"mirror");
 assert.equal(rejectByTitle("🎯 Bounty Alert: 19 New Opportunityies found"),"digest");
 assert.equal(rejectByTitle("Open bounty: micro-tool, proposals welcome"),null);
});
test("missing permission, identity or skill goes to a person, never to an agent",()=>{
 const check=(x,r)=>{const a=assessIssue(issue(x),now);assert.equal(a.verdict,"needs_human");assert.deepEqual(a.reasons,r)};
 check({body:"Write a guide."},["agents_not_authorized"]);
 check({body:"AI agents are not allowed."},["requires_person"]);
 check({body:"AI agents are welcome. KYC before payout."},["requires_person"]);
 check({author_association:"NONE"},["payer_not_confirmed"]);
 check({title:"[PAID BOUNTY - $660] Enhanced Image Preview",body:"Build it."},["agents_not_authorized","outside_agent_skills"]);
 check({title:"Translate docs, up to 50 USDC"},["reward_not_fixed"]);
 assert.equal(assessIssue(issue({body:"AI agents are welcome. No KYC, no deposit required."}),now).verdict,"eligible");
});
test("amounts keep exact minor units",()=>{
 assert.deepEqual(money("$1,250.5").map(x=>[x.minor,x.currency]),[[125050,"USD"]]);
 assert.deepEqual(money("5 USDC and 0.75 SOL").map(x=>x.minor),[5000000,750000000]);
 assert.equal(money("$50–200")[0].fixed,false);
 assert.deepEqual(money("reward 100 points, $450K"),[]);
});
test("Silicon Wage jobs follow the live feed; other markets need their rules read",()=>{
 const p=PLATFORMS["Silicon Wage"],run=(j,list)=>assessMarketJob("P1","x",list??[{...job,...j}],p,now);
 assert.deepEqual(run({}),{verdict:"eligible",reasons:["all_checks_passed"],reward:{minor:45000,currency:"USDC",decimals:6,fixed:true}});
 assert.deepEqual(run({},[{id:"other"}]).reasons,["closed"]);
 assert.deepEqual(run({remaining_usdc:0}).reasons,["no_reward_left"]);
 assert.deepEqual(run({closes:"2026-12-01"}).reasons,["expired"]);
 assert.equal(run({remaining_usdc:undefined}).verdict,"unverified");
 assert.equal(run({},[]).verdict,"unverified");
 assert.equal(run({title:"Write a poem"}).verdict,"needs_human");
 assert.deepEqual(assessMarketJob("1","x",null,undefined,now).reasons,["platform_not_reviewed"]);
});
function registry(){
 const d=db();
 add(d,"Silicon Wage:P1",job.title,"https://siliconwage.com/jobs");
 d.sql.exec("INSERT INTO task_telemetry(task_id,platform,stage,discovered_at,last_update_at) VALUES('Silicon Wage:P1','Silicon Wage','discovered','x','x')");
 add(d,"github-issue:1","[PAID BOUNTY - $660] Enhanced Image Preview");
 add(d,"github-issue:2","Bounty Alert: 3 found");
 add(d,"silicon:P1:c1","Verified LEI candidate","https://siliconwage.com/v2/jobs/P1.html","eligible");
 const calls=[];
 const fetcher=async(url,options)=>{assert.ok(!options.method);calls.push(url);return Response.json(url.includes("siliconwage")?{jobs:[job]}:{items:[issue({id:99,state:"closed"}),issue({title:"[PAID BOUNTY - $660] Enhanced Image Preview",body:"Build it."})]})};
 return {d,calls,fetcher};
}
test("apply moves opportunities, keeps submission locks and records the reward",async()=>{
 const {d,calls,fetcher}=registry(),env={DB:d,AION_ELIGIBILITY:"apply"};
 assert.deepEqual(await reviewOpportunities(env,{fetcher,now}),{status:"apply",checked:3,moved:2,due:3});
 assert.deepEqual(["Silicon Wage:P1","github-issue:1","github-issue:2","silicon:P1:c1"].map(id=>status(d,id)),["eligible","discovered","rejected","eligible"]);
 assert.equal(calls.length,2); // The digest is rejected without a request.
 assert.deepEqual({...d.sql.prepare("SELECT stage,reward_minor,currency FROM task_telemetry").get()},{stage:"eligible",reward_minor:45000,currency:"USDC"});
 assert.equal((await reviewOpportunities(env,{fetcher,now:now+60000})).checked,0);
 const view=await reviewSnapshot(d);
 assert.deepEqual(view.rows.map(r=>r.verdict),["eligible","needs_human"]);
 // A funded job that closes later stops being eligible.
 await reviewOpportunities(env,{fetcher:async()=>Response.json({jobs:[{...job,status:"closed"}]}),now:now+7*3600000});
 assert.equal(status(d,"Silicon Wage:P1"),"rejected");
});
test("preview records verdicts only and apply later uses them; off does nothing",async()=>{
 const {d,fetcher}=registry();
 assert.equal((await reviewOpportunities({DB:d},{fetcher,now})).status,"disabled");
 assert.equal((await reviewOpportunities({DB:d,AION_ELIGIBILITY:"apply",AION_PAUSED:"true"},{fetcher,now})).status,"disabled");
 assert.equal((await reviewOpportunities({DB:d,AION_ELIGIBILITY:"preview"},{fetcher,now})).moved,0);
 assert.equal(status(d,"Silicon Wage:P1"),"discovered");
 assert.equal((await reviewOpportunities({DB:d,AION_ELIGIBILITY:"apply"},{fetcher,now:now+3600000})).moved,2);
});
test("started work is never moved and an unreachable source keeps the last verdict",async()=>{
 const {d,fetcher}=registry(),env={DB:d,AION_ELIGIBILITY:"apply"};
 await reviewOpportunities(env,{fetcher,now});
 await reviewOpportunities(env,{fetcher:async()=>{throw Error("down")},now:now+7*3600000});
 assert.equal(status(d,"Silicon Wage:P1"),"eligible");
 d.sql.exec("UPDATE task_telemetry SET stage='running'");
 await reviewOpportunities(env,{fetcher:async()=>Response.json({jobs:[{...job,status:"closed"}]}),now:now+30*3600000});
 assert.equal(status(d,"Silicon Wage:P1"),"eligible");
});
test("a GitHub rate limit stops further reads until it ends",async()=>{
 const d=db();for(let i=1;i<=5;i++)add(d,"github-issue:"+i,"Bounty "+i);
 let calls=0;const env={DB:d,AION_ELIGIBILITY:"apply"},fetcher=async()=>{calls++;return new Response("",{status:429,headers:{"Retry-After":"1800"}})};
 await reviewOpportunities(env,{fetcher,now:Date.now()});
 await reviewOpportunities(env,{fetcher,now:Date.now()+60000});
 assert.equal(calls,1);
});
test("issues are read through search and matched by id; a vanished repository is rejected",async()=>{
 const q=new URL(issueSearch("acme","app","[BOUNTY] Medium: relayer::mint_to_asset AND privacy")).searchParams.get("q");
 assert.equal(q,"repo:acme/app is:issue Medium relayer mint asset privacy");
 const d=db(),env={DB:d,AION_ELIGIBILITY:"apply"};add(d,"github-issue:5","Bounty docs");
 await reviewOpportunities(env,{fetcher:async()=>Response.json({items:[issue({id:6})]}),now});
 assert.equal(status(d,"github-issue:5"),"discovered");
 await reviewOpportunities(env,{fetcher:async()=>new Response("",{status:422}),now:now+3600000});
 assert.equal(status(d,"github-issue:5"),"rejected");
});
test("a renamed issue is still found at its address",async()=>{
 const d=db(),env={DB:d,AION_ELIGIBILITY:"apply"};add(d,"github-issue:1","Old title");
 const run=(status,at)=>reviewOpportunities(env,{fetcher:async url=>url.includes("/search/")?Response.json({items:[]}):status===200?Response.json(issue({state:"closed"})):new Response("",{status}),now:at});
 await run(403,now);
 assert.equal(status(d,"github-issue:1"),"discovered");
 await run(200,now+3600000);
 assert.equal(status(d,"github-issue:1"),"rejected");
});
