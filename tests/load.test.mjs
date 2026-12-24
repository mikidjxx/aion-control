import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import worker,{MANAGER_CRON} from "../src/worker.mjs";
import {planFleet} from "../src/fleet-manager.mjs";
import {tick} from "../src/scheduler.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {FREE,meter} from "../src/usage-meter.mjs";
import {saveFocus} from "../src/focus.mjs";
import {EXECUTOR_CRON} from "../src/work-executor.mjs";
import {RADAR_CRON} from "../src/rewards-radar.mjs";
import {POOL_CRON} from "../src/pool-finder.mjs";
// Load test: each agent alone, then every clock of the Worker together for six hours, with slow and failing sources.
// Nothing real is called, and no request may write to the outside except engine and search calls.
const start=Date.parse("2026-12-24T11:00:00Z"),minute=60000;
// Two engines switched on, as in production, so that their quota bookkeeping is counted too.
async function live(){
 const DB=database();
 await ensureInfrastructure(DB);
 DB.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='active' WHERE provider IN ('groq','cloudflare')");
 await syncIntegrationKnowledge(DB);await syncContracts(DB);
 return DB;
}
const env=DB=>({DB,AION_D1_ROUTING:"yes",AION_SCHEDULER_ENABLED:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_ELIGIBILITY:"apply",AION_SILICON_SUBMIT:"false",
 AION_EDGE_ZERO_SPEND:"confirmed",AION_EDGE_MODEL:"@cf/google/gemma-4-26b-a4b-it",AION_CF_FREE_VERIFIED:"true",AION_SHARED_MEMORY:"yes",
 AION_GROQ_ZERO_SPEND:"confirmed",AION_GROQ_FREE_VERIFIED:"true",AION_GROQ_MODEL:"openai/gpt-oss-120b",GROQ_API_KEY:"test",
 AI:{run:async(model,input)=>input.text?{data:input.text.map(()=>[1,.5,-.2])}:{response:"{}",choices:[{message:{content:"{}"},finish_reason:"stop"}],usage:{total_tokens:9}}}});
function network(t){
 let n=0;const posts=new Set();
 t.mock.method(globalThis,"fetch",async(raw,o={})=>{
  const u=new URL(raw.url??raw);n++;
  if((o.method??"GET")!=="GET")posts.add(u.hostname);
  if(n%17===0)return new Response("",{status:429,headers:{"Retry-After":"120"}});
  if(n%11===0)throw Error("offline");
  if(u.hostname==="api.groq.com")return Response.json({choices:[{message:{content:"{}"},finish_reason:"stop"}],usage:{total_tokens:9}});
  if(u.pathname==="/search/issues")return Response.json({items:Array.from({length:5},(_,i)=>({id:n*10+i,title:"Bounty "+n+" 50 USDC",html_url:"https://github.com/o"+n%9+"/r/issues/"+(n*10+i),state:"open",labels:[],assignees:[],body:"Reward 50 USDC"}))});
  if(u.hostname==="hn.algolia.com")return Response.json({hits:Array.from({length:20},(_,i)=>({objectID:n+"-"+i,title:"Free crypto faucet "+n,url:"https://faucet"+n+"x"+i+".example.com/"}))});
  return Response.json({items:[],data:[],hits:[],jobs:[],servers:[],results:[]});
 });
 return posts;
}
test("each agent alone stays inside the queries one run may use",async t=>{
 network(t);
 for(const focus of ["all","paid_work","pools"])for(let agentIndex=0;agentIndex<5;agentIndex++){
  const DB=await live();await saveFocus(DB,focus);
  const counted=meter(DB);
  await tick({...env(DB),DB:counted},start,{agentIndex,runKey:"load"});
  assert.ok(counted.used.queries>5&&counted.used.queries<FREE.queries_per_run,focus+" "+agentIndex+": "+counted.used.queries);
 }
});
test("with every engine on, the search and the engine checks still fit in their own runs",async t=>{
 network(t);t.mock.method(console,"warn",()=>{});
 const DB=await live();DB.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='active'");
 const all={...env(DB),OPENROUTER_API_KEY:"t",REQUESTY_API_KEY:"t",ZAI_API_KEY:"t",SEALION_API_KEY:"t",AION_OPENROUTER_FREE_VERIFIED:"true"};
 for(let i=0;i<12;i++)for(const cron of ["*/5 * * * *",RADAR_CRON]){
  const counted=meter(DB);await worker.scheduled({cron,scheduledTime:Date.now()+i*5*minute},{...all,DB:counted});
  assert.ok(counted.used.queries<FREE.queries_per_run,cron+": "+counted.used.queries);
 }
});
test("pool rounds do not decide whose turn it is: every agent searches for paid work",async()=>{
 const DB=await live(),jobs=["Crypto Work","Node & Network","Dust & Rewards","Test & Earn","Survey Agent"].map(a=>[a]),turns=[];
 const add=(id,agent,time)=>DB.sql.prepare("INSERT INTO agent_runs VALUES(?,?,?,?,'research_complete','{}')").run(id,agent,new Date(time).toISOString(),new Date(time).toISOString());
 for(let i=0;i<4;i++)DB.sql.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES(?,'Test & Earn',?,'t','eligible')").run("o"+i,"https://a.b/"+i);
 for(let m=0;m<100;m++){
  const time=start+m*minute;
  if(m%5===0){const plan=await planFleet(DB,jobs,time);turns.push(plan.selected);add("cron-"+m,plan.selected,time)}
  add("cron-"+m+"-pools-"+m%5,jobs[m%5][0],time);
 }
 const share=a=>turns.filter(x=>x===a).length;
 for(const [a] of jobs)assert.ok(share(a)>=3,a+": "+share(a));
 assert.ok(share("Test & Earn")>=share("Crypto Work"),"eligible offers still give precedence");
});
test("a repeated search reads the next pages instead of the same five posts",async t=>{
 network(t);const DB=await live();await saveFocus(DB,"all");const seen=[],real=globalThis.fetch;
 t.mock.method(globalThis,"fetch",(u,o)=>{if(String(u.url??u).includes("/search/issues"))seen.push(String(u.url??u));return real(u,o)});
 t.mock.timers.enable({apis:["Date"],now:start});
 for(let i=0;i<30;i++){t.mock.timers.setTime(start+i*5*minute);await tick(env(DB),start+i*5*minute,{agentIndex:0})}
 const by=Map.groupBy(seen,u=>u.split("&q=")[1].split("&")[0]),repeated=[...by.values()].find(l=>l.length>2);
 assert.deepEqual(repeated.slice(0,3).map(u=>/&page=(\d)/.exec(u)?.[1]??"1"),["1","2","3"]);
});
test("six hours of all clocks together: no lost run, no run over the limit, no income invented",{timeout:240000},async t=>{
 const DB=await live();
 t.mock.timers.enable({apis:["Date"],now:start});
 const later=globalThis.setTimeout;t.mock.method(globalThis,"setTimeout",(f,ms,...a)=>later(f,ms>=1000&&ms<8000?0:ms,...a));
 t.mock.method(console,"warn",()=>{});
 const posts=network(t),failed=[];
 for(let m=0;m<360;m++){
  const time=start+m*minute;t.mock.timers.setTime(time);
  const crons=[POOL_CRON];
  if(m%5===0)crons.push("*/5 * * * *");
  if(m%5===2)crons.push(RADAR_CRON);
  if(m%5===3)crons.push(EXECUTOR_CRON);
  if(m%5===4)crons.push(MANAGER_CRON);
  // Cloudflare may deliver the same clock twice.
  const runs=[...crons,...(m%60===0?crons:[])].map(cron=>worker.scheduled({cron,scheduledTime:time},env(DB)));
  for(const r of await Promise.allSettled(runs))if(r.status==="rejected")failed.push(m+": "+r.reason?.message);
 }
 const all=q=>DB.sql.prepare(q).all(),usage=all("SELECT job,SUM(runs) runs,MAX(max_queries) most FROM usage_daily GROUP BY job");
 console.log(JSON.stringify({usage,posts:[...posts],failed:failed.length}));
 assert.deepEqual(failed.slice(0,3),[]);
 for(const j of usage)assert.ok(j.most<=FREE.queries_per_run,j.job+" used "+j.most);
 assert.equal(usage.find(j=>j.job==="learning").runs,6);
 assert.equal(all("SELECT COUNT(*) n FROM agent_runs WHERE status='running'")[0].n,0);
 assert.equal(new Set(all("SELECT DISTINCT agent FROM agent_runs WHERE id LIKE 'cron-%'").map(r=>r.agent)).size,5);
 assert.equal(all("SELECT COUNT(*) n FROM payments")[0].n,0);
 assert.equal(all("SELECT COUNT(*) n FROM work_orders WHERE submitted_at IS NOT NULL")[0].n,0);
 assert.deepEqual([...posts].filter(h=>!["api.groq.com","api.keenable.ai","siliconwage.com"].includes(h)),[]);
});
