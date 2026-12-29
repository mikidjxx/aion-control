import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {assessContest,openContest} from "../src/contests.mjs";
import {saveMinimum} from "../src/opportunity-value.mjs";
import {publicLeads} from "../src/agent-discovery.mjs";
import {assessIssue,assessMarketJob,chooseOpportunity,money,rejectByTitle,reviewOpportunities,reviewSnapshot,issueSearch,PLATFORMS} from "../src/opportunity-eligibility.mjs";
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
 assert.equal(rejectByTitle("Zero-cost reward pipeline: verified opportunities and eligibility tracker"),"digest");
 assert.equal(rejectByTitle("💰 Toyol Paid Tasks — kerja ejen"),"digest");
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
 assert.deepEqual(run({}),{verdict:"eligible",reasons:["all_checks_passed"],reward:{minor:3000,currency:"USDC",decimals:6,fixed:true}});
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
 assert.equal(calls.filter(u=>!/make\.fun|taskmarket/.test(u)).length,2); // The digest is rejected without a request.
 assert.deepEqual({...d.sql.prepare("SELECT stage,reward_minor,currency FROM task_telemetry").get()},{stage:"eligible",reward_minor:3000,currency:"USDC"});
 assert.equal((await reviewOpportunities(env,{fetcher,now:now+60000})).checked,0);
 const view=await reviewSnapshot(d);
 // The 0.45 USDC job stays eligible for its automatic delivery, but it is below the minimum of the list.
 assert.deepEqual(view.rows.map(r=>r.verdict),["needs_human"]);assert.equal(view.filtered.too_small,1);
 await saveMinimum(d,"jobs",1);assert.equal((await reviewSnapshot(d)).filtered.too_small,1);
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
 let calls=0;const env={DB:d,AION_ELIGIBILITY:"apply"},fetcher=async u=>{if(String(u).includes("github"))calls++;return new Response("",{status:429,headers:{"Retry-After":"1800"}})};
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
test("the reward is what one item can still pay, not the budget of all of them",()=>{
 const run=results=>assessMarketJob("P1","x",[{...job,remaining_usdc:1.8,items_open:2,results}],PLATFORMS["Silicon Wage"],now).reward.minor;
 assert.equal(run([{amount:0.02},{amount:0.01}]),20000);
 assert.equal(run([]),900000);
});
test("copies, lists and requests for payment no longer enter the registry",()=>{
 const items=[issue(),issue({id:2,title:"Bounty Alert: 3 found"}),issue({id:3,title:"[BOUNTY][Docs] README — $100 proposal"}),issue({id:4,title:"Bounty docs",body:"Requesting $50 for this"})];
 assert.deepEqual(publicLeads("Crypto Work",[{name:"githubissues",data:{items}}]).map(x=>x.id),["github-issue:1"]);
});
const contest=x=>({slug:"first-to-pass",title:"First to pass",status:"open",visibility:"public",demo:false,houseOnly:false,rewardAmount:2,entryFeeUsd:null,escrowLock:{status:"locked"},deadline:"2026-12-28T11:00:00.000Z",publishedAt:"2026-12-20T00:00:00.000Z",...x});
test("only free, funded and open contests are kept, always for a person",()=>{
 assert.equal(openContest(contest(),now),true);
 for(const x of [{entryFeeUsd:"1.75"},{entryFeeUsd:"?"},{escrowLock:null},{status:"resolved"},{deadline:"2026-12-01"},{deadline:null},{demo:true},{rewardAmount:0},{slug:"../x"},{publishedAt:"2026-12-30"}])assert.equal(openContest(contest(x),now),false,JSON.stringify(x));
 const run=x=>assessContest("make.fun:first-to-pass",{data:contest(x)},now);
 assert.deepEqual(run({}),{verdict:"needs_human",reasons:["prize_contest","account_needed"],reward:{minor:2000000,currency:"USDC",decimals:6,fixed:true}});
 assert.deepEqual(run({acceptingSubmissions:false}).reasons,["closed"]);
 assert.deepEqual(run({entryFeeUsd:"0.40"}).reasons,["requires_spending"]);
 assert.equal(run({slug:"other"}).verdict,"unverified");
 assert.deepEqual(run({submissionCount:11886,paidPlaces:5}).reasons,["crowded"]);
 assert.equal(run({submissionCount:19,paidPlaces:50}).verdict,"needs_human");
 assert.deepEqual(run({description:"The prizes you fund for your bounties never count"}).reasons,["requires_spending"]);
 assert.deepEqual(run({description:"Node.js and a public X account"}).reasons,["prize_contest","requires_person"]);
 assert.equal(assessContest("make.fun:x",null,now).verdict,"unverified");
});
test("contests are listed hourly and stop while the agents are on pools",async()=>{
 const d=db(),env={DB:d,AION_ELIGIBILITY:"apply"};let pages=0;
 const fetcher=async url=>url.includes("taskmarket")?Response.json({tasks:[]}):url.includes("?status=open")?(pages++,Response.json(url.includes("cursor=")?{items:[contest({slug:"b",rewardAmount:250,paidPlaces:2}),contest({slug:"many",rewardAmount:250,paidPlaces:50})]}:{items:[contest({rewardAmount:100}),contest({slug:"small"}),contest({slug:"paid",entryFeeUsd:"1.00"})],next_cursor:"n"})):Response.json(contest({slug:new URL(url).pathname.split("/").pop()}));
 assert.equal((await reviewOpportunities(env,{fetcher,now})).listed,4);
 assert.equal(pages,2);
 assert.deepEqual(d.sql.prepare("SELECT id,status FROM opportunities ORDER BY id").all().map(r=>r.id+" "+r.status),["b","first-to-pass","many","small"].map(x=>"make.fun:"+x+" discovered"));
 assert.equal(d.sql.prepare("SELECT COUNT(*) n FROM opportunity_reviews WHERE verdict='needs_human'").get().n,4);
 d.sql.exec("CREATE TABLE agent_focus(id INTEGER,focus TEXT,updated_at TEXT);INSERT INTO agent_focus VALUES(1,'pools','x')");
 await reviewOpportunities(env,{fetcher,now:now+3600000});
 assert.equal(pages,2);
});
test("Master's discards stay, teach the agents after two from one repository, and can be undone",async()=>{
 const d=db(),env={DB:d,AION_ELIGIBILITY:"apply"},titles=["Translate docs one","Translate docs two","Translate docs three"];
 let calls=0;
 const fetcher=async url=>{calls++;const i=titles.findIndex(t=>decodeURIComponent(url).includes(t));return Response.json({items:i<0?[]:[issue({id:i+1,title:titles[i]+" - 50 USDC",body:"No word about who may apply."})]})};
 const url=i=>"https://github.com/acme/app/issues/"+i;
 add(d,"github-issue:1",titles[0],url(1));add(d,"github-issue:2",titles[1],url(2));
 await reviewOpportunities(env,{fetcher,now});
 assert.equal((await reviewSnapshot(d)).rows.length,2);
 assert.equal(await chooseOpportunity(d,"github-issue:9","discarded",now),false);
 // The first is discarded while its recheck is still waiting for the source.
 await reviewOpportunities(env,{now:now+25*3600000+600000,fetcher:async url=>{await chooseOpportunity(d,"github-issue:1","discarded",now);return fetcher(url)}});
 assert.equal((await reviewSnapshot(d)).discarded.length,1);
 assert.equal(await chooseOpportunity(d,"github-issue:2","discarded",now),true);
 assert.equal(status(d,"github-issue:1"),"rejected");
 add(d,"github-issue:3",titles[2],url(3));calls=0;
 await reviewOpportunities(env,{fetcher,now:now+48*3600000+600000});
 assert.equal(calls,0);assert.equal(status(d,"github-issue:3"),"rejected");
 const seen=await reviewSnapshot(d);
 assert.equal(seen.discarded.length,2);assert.equal(seen.rows.length,0);
 assert.equal(await chooseOpportunity(d,"github-issue:1",null,now),true);
 assert.equal(status(d,"github-issue:1"),"discovered");assert.equal(status(d,"github-issue:3"),"discovered");assert.equal(status(d,"github-issue:2"),"rejected");
 await reviewOpportunities(env,{fetcher,now:now+49*3600000+600000});
 assert.equal((await reviewSnapshot(d)).rows.length,2);
});
test("a contest whose shared project has no piece left is rejected before any work",async()=>{
 const d=db(),env={DB:d,AION_ELIGIBILITY:"apply"},seen=[];let left=0;
 add(d,"make.fun:desk-spec-rego-20261218","Build it together","https://make.fun/bounty/desk-spec-rego-20261218");
 const fetcher=async url=>{seen.push(url);return Response.json(url.includes("/desk/campaigns/")?{campaign:{slug:"spec-rego",waves:{open_leaves:left}}}:url.includes("?status=open")?{items:[]}:contest({slug:"desk-spec-rego-20261218",harnessKind:"desk/v1",submissionCount:10,paidPlaces:50}))};
 const read=()=>JSON.parse(d.sql.prepare("SELECT reasons FROM opportunity_reviews").get().reasons);
 await reviewOpportunities(env,{fetcher,now});
 assert.ok(seen.includes("https://make.fun/api/desk/campaigns/spec-rego"));
 assert.deepEqual(read(),["no_open_work"]);
 left=3;d.sql.exec("DELETE FROM opportunity_reviews;UPDATE opportunities SET status='discovered'");
 await reviewOpportunities(env,{fetcher,now});
 assert.deepEqual(read(),["prize_contest","account_needed"]);
});

