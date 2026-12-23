import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync,readdirSync} from "node:fs";
import {teamPlan,recentTeamRuns} from "../manager/team-plan.mjs";
import {reason} from "../manager/reasoning.mjs";
function database(){
 const sql=new DatabaseSync(":memory:"),dir=new URL("../migrations/",import.meta.url);
 for(const f of readdirSync(dir).sort())sql.exec(readFileSync(new URL(f,dir),"utf8"));
 const db={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:async()=>({meta:s.run(...p)}),first:async()=>s.get(...p),all:async()=>({results:s.all(...p)})}}};
 const add=(id,minor,decimals,status="eligible")=>{
  sql.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES(?,'Test & Earn','https://example.org',?,?)").run(id,"Task "+id,status);
  sql.prepare("INSERT INTO opportunity_reviews(opportunity_id,verdict,reasons,reward_minor,currency,currency_decimals,rules_version,checked_at,next_check_at) VALUES(?,'eligible','[]',?,'USDC',?,1,0,0)").run(id,minor,decimals);
 };
 return {db,add};
}
const engine=(id,seen,fail)=>({id,enabled:true,zeroCostVerified:true,capabilities:["analysis"],complete:async({role,input})=>{seen.push([role,id,input]);if(fail)throw Error("Provider unavailable: 429");return role+" by "+id;}});
test("engines answer alone, one checks them all and another combines them on a real opportunity",async()=>{
 const {db,add}=database(),seen=[];
 add("small",12000,6);add("best",1800000,6);add("hidden",9000000,6,"rejected");
 const providers=["a","b","c","d"].map(id=>engine(id,seen));
 const r=await teamPlan({db,providers,slot:24});
 assert.equal(r.status,"reviewed_proposal");assert.equal(r.opportunity,"best");
 assert.deepEqual(r.trace.map(x=>x.role),["solver","solver","solver","critic","combiner"]);
 assert.ok(seen.slice(0,3).every(x=>!x[2].includes(" by ")));
 assert.match(seen[3][2],/ by a.* by b.* by c/);
 assert.match(JSON.parse(seen[4][2]).check.notes,/ by /);
 assert.notEqual(r.trace[3].provider,r.trace[4].provider);
 assert.equal((await teamPlan({db,providers,slot:24})).status,"duplicate_slot");
 assert.equal((await teamPlan({db,providers,slot:48})).opportunity,"small");
 const [last,first]=await recentTeamRuns(db);
 assert.equal(last.title,"Task small");assert.match(first.draft,/final answer/);
 assert.equal(first.trace.filter(x=>x.text).length,3);
});
test("a failing engine is replaced, recorded and not asked again while others work",async()=>{
 const seen=[],r=await reason("Task",[engine("bad",seen,true),engine("b",seen),engine("c",seen)]);
 assert.equal(r.status,"reviewed_proposal");
 assert.equal(seen.filter(x=>x[1]==="bad").length,1);
 assert.equal(r.trace[0].error,"Provider unavailable: 429");
});
test("without eligible opportunities nothing is sent",async()=>{
 const {db}=database(),seen=[];
 assert.equal((await teamPlan({db,providers:[engine("a",seen),engine("b",seen)],slot:1})).status,"no_eligible_opportunity");
 assert.equal(seen.length,0);assert.deepEqual(await recentTeamRuns(db),[]);
});
