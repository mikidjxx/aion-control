import {saveFocus} from "../src/focus.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {tick} from "../src/scheduler.mjs";
import {resolvePrimary,exclusion} from "../src/primary-evidence.mjs";
import {signals} from "../src/execution-intelligence.mjs";
const url=i=>"https://github.com/example/project/issues/"+i;
const issue=i=>({title:"Bounty "+i,id:i,html_url:url(i),state:"open",body:"Reward 15 USDC. AI agents allowed."});
const mirror=i=>({...issue(i+100),body:"Source URL\n"+url(i)});
test("original state wins over copies, duplicate links and proposals",async()=>{
 const r=[{name:"githubissues",data:{items:[mirror(1),mirror(1),mirror(2),mirror(3),{title:"Bounty proposal"}]}}];
 const stats=await resolvePrimary(r,{fetcher:async u=>Response.json(u.endsWith("/1")?{...issue(1),state:"closed"}:issue(2))});
 assert.equal(stats.checked,2);assert.equal(stats.closed,1);assert.equal(stats.proposals,1);assert.deepEqual(r[0].data.items,[issue(2)]);
});
test("no arbitrary redirects or retries after quota errors",async()=>{
 const r=[{name:"githubissues",data:{items:[null,mirror(1),mirror(2)]}}];
 const stats=await resolvePrimary(r,{fetcher:async()=>new Response("",{status:429})});
 assert.equal(stats.checked,1);assert.equal(r[0].data.items.length,0);assert.ok(r[0].retryAt>Date.now());
 assert.equal(exclusion({title:"Bounty proposal"}),"proposal");
 for(const phrase of ["Automated submissions are prohibited","Requires a deposit","only humans"])assert.equal(signals(phrase).conflict,true);
});
test("5000 invocations, shared SQLite, fifty competing deliveries per slot",async t=>{
 const sql=new DatabaseSync(":memory:");t.after(()=>sql.close());
 sql.exec(readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 const DB={prepare(q){const stmt=sql.prepare(q);let args=[];return {bind(...params){args=params;return this},async first(){return stmt.get(...args)??null},async all(){return {results:stmt.all(...args)}},async run(){return {meta:stmt.run(...args)}}}}};
 await saveFocus(DB,"all");
 const start=Date.UTC(2026,11,23,0,0);
 t.mock.timers.enable({apis:["Date"],now:start});
 const sleep=globalThis.setTimeout;
 t.mock.method(globalThis,"setTimeout",(fn,ms,...a)=>sleep(fn,ms===1100?0:ms,...a));
 const data=process.env.AION_REPLAY_FILE?JSON.parse(readFileSync(process.env.AION_REPLAY_FILE,"utf8")):Array.from({length:17},(_,i)=>issue(i+1));
 const primaries=new Map(data.slice(17).map(x=>[x.html_url,x]));
 let turn=0,reads=0,writes=0,throttled=0,errors=0;
 t.mock.method(globalThis,"fetch",async(raw,opts={})=>{
  if((opts.method??"GET")!=="GET"){writes++;throw Error("unexpected write")}
  reads++;
  const u=new URL(raw);
  if(u.pathname.startsWith("/repos/")){
   const x=primaries.get("https://github.com/"+u.pathname.slice(7));
   return x?Response.json(x):new Response("",{status:404});
  }
  if(u.pathname==="/search/issues")return Response.json({items:Array.from({length:5},(_,i)=>data[(turn+i)%17])});
  if(reads%13===0){throttled++;return new Response("",{status:429,headers:{"Retry-After":"300"}})}
  if(reads%7===0){errors++;throw Error("offline")}
  if(u.hostname==="siliconwage.com")return Response.json({jobs:[]});
  return Response.json({items:[],data:[],hits:[],servers:[]});
 });
 const durations=[];
 for(;turn<100;turn++){
  const time=start+turn*300000;t.mock.timers.setTime(time);
  const ts=performance.now();
  await Promise.all(Array.from({length:50},()=>tick({DB},time)));
  durations.push(performance.now()-ts);
 }
 const rows=sql.prepare("SELECT agent,status,summary FROM agent_runs WHERE id LIKE 'cron-%'").all();
 const byAgent={};let primary=0,closed=0;
 for(const r of rows){
  byAgent[r.agent]=(byAgent[r.agent]??0)+1;
  const s=JSON.parse(r.summary);primary+=s.optional.primary.checked;closed+=s.optional.primary.closed;
  assert.equal(s.ai.credited,false);assert.equal(s.ai.authorizedAction,false);
 }
 durations.sort((a,b)=>a-b);
 console.log(JSON.stringify({invocations:5000,unique:rows.length,byAgent,reads,throttled,errors,writes,primary,closed,p95BatchMs:durations[94],failed:rows.filter(x=>x.status==="failed").length}));
 assert.equal(writes,0);assert.equal(rows.length,100);assert.equal(Object.keys(byAgent).length,5);
 assert.equal(rows.filter(x=>x.status==="running").length,0);
 assert.equal(sql.prepare("SELECT COUNT(*) AS n FROM payments").get().n,0);
});

test("closed items are shared for an hour before rechecking for reopenings",async()=>{
 const shared=[{started_at:new Date(0).toISOString(),closedUrls:[url(1)]}];
 for(const time of [100,3600000]){
  const feed={name:"githubissues",data:{items:[mirror(1)]}};
  const r=await resolvePrimary([feed],{shared,now:()=>time,fetcher:async()=>Response.json(issue(1))});
  assert.equal(r.cachedClosed,time<3600000?1:0);
  assert.equal(feed.data.items.length,time<3600000?0:1);
 }
});
