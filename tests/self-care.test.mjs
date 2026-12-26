import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import {database} from "./helpers/d1.mjs";
import {selfCare,readControls,careSnapshot,findFaults,tidyHistory} from "../src/self-care.mjs";
import {KNOBS,armAt,startState,readState,settingsAt,tuneRound,openTrials} from "../src/self-tuning.mjs";
import {acceptTrial,dailyReview} from "../src/system-review.mjs";
import {saveFocus} from "../src/focus.mjs";
const hour=3600000,day=24*hour,start=Date.parse("2026-12-26T00:26:00Z");
const adder=DB=>{const s=DB.sql.prepare("INSERT INTO agent_runs VALUES(?,?,?,?,?,?)");let n=0;
 return (time,attempts,{id="cron-"+n+"-pools-1",status="research_complete"}={})=>{n++;const at=new Date(time).toISOString();s.run(id.replace("#",n),"Crypto Work",at,at,status,JSON.stringify({optional:{freeReason:{attempts}}}))}};
const call=(ms,ok=true)=>({provider:ok?"a":"b",status:ok?"advice":"unavailable",elapsedMs:ms});
// Three days of runs: the trial hours behave as given.
async function experiment(trial,control,hours=26){
 const DB=database(),add=adder(DB);
 assert.equal((await tuneRound(DB,start)).status,"started");
 const since=Math.ceil(start/hour)*hour;let r;
 for(let h=0;h<hours;h++){
  for(let i=0;i<12;i++){const t=since+h*hour+i*300000;add(t,(armAt(t)==="trial"?trial:control)(i))}
  r=await tuneRound(DB,since+(h+1)*hour);if(r.outcome)break;
 }
 return {DB,r,state:readState(DB.sql.prepare("SELECT body FROM self_tuning").get().body)};
}
test("a better value is adopted, a useless one is dropped, a harmful one is stopped early",async()=>{
 const good=await experiment(i=>[call(2000+i*100)],i=>[call(40000+i*100,false),call(2000)]);
 assert.equal(good.r.outcome,"adopted");assert.equal(good.state.values.review_timeout,30);
 assert.equal(good.state.trial.knob,"review_timeout");assert.equal(good.state.trial.value,20);
 const same=await experiment(i=>[call(2000+i*100)],i=>[call(2000+i*100)]);
 assert.equal(same.r.outcome,"kept");assert.equal(same.state.values.review_timeout,45);
 const bad=await experiment(()=>[call(1000,false)],i=>[call(3000+i*100)]);
 assert.equal(bad.r.outcome,"stopped");assert.equal(bad.state.values.review_timeout,45);
 assert.ok(bad.DB.sql.prepare("SELECT ended_at-started_at t FROM self_experiments WHERE outcome='stopped'").get().t<day);
 // Two readings a run: losing one of them in every run is not better, however fast.
 const half=await experiment(i=>[call(1000+i),call(30000,false)],i=>[call(1000+i),call(40000)]);
 assert.notEqual(half.r.outcome,"adopted");
 // Faster but with fewer answers is not better.
 const fast=await experiment(i=>[call(1000,i%12>1)],i=>[call(3000+i*100)]);
 assert.notEqual(fast.r.outcome,"adopted");
});
test("only listed values are ever used, and both arms see every hour of the day",()=>{
 const odd=readState(JSON.stringify({values:{review_timeout:9999,spend:1},trial:{knob:"spend",value:5,since:1},tested:{}}));
 assert.deepEqual(odd,startState());assert.deepEqual(readState("broken"),startState());
 const s={...startState(),trial:{knob:"review_timeout",value:20,since:0}};
 for(let h=0;h<24;h++)assert.notEqual(settingsAt(s,start+h*hour).review_timeout,settingsAt(s,start+day+h*hour).review_timeout);
 for(const k of Object.values(KNOBS))assert.ok(k.values.length>1);
});
test("faults are noticed once, repaired where possible and closed when over",async()=>{
 const DB=database(),add=adder(DB),env={DB};
 DB.sql.exec("CREATE TABLE IF NOT EXISTS ai_provider_backoff(provider TEXT PRIMARY KEY,cooldown_until INTEGER NOT NULL,reason TEXT NOT NULL)");
 DB.sql.exec(`INSERT INTO ai_provider_backoff VALUES('x',${start+day},'repeated_failures'),('y',${start+day},'rate_limit')`);
 for(let i=1;i<9;i++)add(start-i*60000,[call(100,false)]);
 await selfCare(env,start);
 const open=()=>DB.sql.prepare("SELECT kind,action FROM self_events WHERE closed_at IS NULL ORDER BY id").all().map(x=>x.kind);
 assert.deepEqual(open(),["clock_stopped","clock_stopped","engines_down"]);
 assert.deepEqual(DB.sql.prepare("SELECT provider FROM ai_provider_backoff WHERE cooldown_until=0").all().map(x=>x.provider),["x"]);
 const later=start+hour;
 for(let i=1;i<9;i++){add(later-i*60000,[call(100),{...call(100),provider:"c"}]);add(later-i*60000,[],{id:"cron-#"});add(later-i*60000,[],{id:"radar-#"})}
 await selfCare(env,later);assert.deepEqual(open(),[]);
 assert.deepEqual(await selfCare({DB,AION_PAUSED:"true"},later),{status:"paused"});
 assert.deepEqual(findFaults({jobs:[],engines:[]},{focus:"all",limited:true}).map(f=>f.kind),["daily_limit"]);
});
test("after a month only empty or repeated runs go, and only from summarised days",async()=>{
 const DB=database(),old=start-33*day,put=(id,x,o={})=>DB.sql.prepare("INSERT INTO agent_runs(id,agent,started_at,finished_at,status,summary) VALUES(?,?,?,'x',?,?)")
  .run(id,o.agent??"Crypto Work",new Date((o.at??old)+(o.n??0)*60000).toISOString(),o.status??"research_complete",typeof x==="string"?x:JSON.stringify(x));
 const nothing={publicLeads:{inserted:0},optional:{freeReason:{status:"no_candidates"}}};
 put("cron-1-empty",nothing);put("radar-1",{leads:[],learningFeedback:{newLeads:0}});put("manager-1",{outcome:{newLeads:0}});
 put("cron-2-a",{optional:{freeReason:{status:"advice"}}});put("cron-2-b",{optional:{freeReason:{status:"advice"}}},{n:5});
 put("cron-3",{publicLeads:{inserted:2}});put("cron-4-pools-1",{pools:{inserted:0,candidates:1}});put("radar-2",{leads:[{}]});
 put("cron-5",nothing,{status:"failed"});put("manager-2",{outcome:{status:"failed",newLeads:0,error:"x"}});put("manager-3",{outcome:{status:"failed",newLeads:0,error:"x"}},{n:5});put("cron-6","broken");put("cron-7","[]");put("resources:1",nothing);put("silicon-single-delivery",nothing);
 put("cron-8-recent",nothing,{at:start-30*day});put("cron-9-unsummed",nothing,{at:start-32*day});
 DB.sql.prepare("INSERT INTO run_daily VALUES(?,'Crypto Work','agents',1,1,0,0,0,0,0)").run(new Date(old).toISOString().slice(0,10));
 DB.sql.prepare("INSERT INTO run_daily VALUES(?,'Crypto Work','agents',1,1,0,0,0,0,0)").run(new Date(start-30*day).toISOString().slice(0,10));
 const ids=()=>DB.sql.prepare("SELECT id FROM agent_runs ORDER BY id").all().map(x=>x.id),before=ids();
 await selfCare({DB},start);assert.deepEqual(ids(),before,"not at this hour");
 assert.deepEqual(await tidyHistory(DB,start),{removed:4});
 const gone=before.filter(x=>!ids().includes(x));assert.deepEqual(gone,["cron-1-empty","cron-2-a","manager-1","radar-1"]);
 assert.equal((await careSnapshot(DB)).removed,4);
 assert.deepEqual(await tidyHistory(DB,start),{removed:0});
});
test("finished days are summarised once and no recent run is deleted",async()=>{
 const DB=database(),add=adder(DB),env={DB};
 for(const back of [1,2])for(let i=0;i<5;i++)add(start-back*day+i*60000,[call(1000),call(3000,false)]);
 add(start-60000,[call(1000)]);
 const before=DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs").get().n;
 for(let h=0;h<4;h++)await selfCare(env,start+h*60000);
 const rows=DB.sql.prepare("SELECT * FROM run_daily ORDER BY day").all();
 assert.deepEqual(rows.map(r=>[r.day,r.job,r.runs,r.engine_calls,r.engine_answers,r.engine_seconds]),[["2026-12-24","pools",5,10,5,20],["2026-12-25","pools",5,10,5,20]]);
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs").get().n,before);
});
test("the task is read together with the settings, also before the tables exist, and the panel shows both",async()=>{
 const DB=database();DB.sql.exec("DROP TABLE self_tuning");
 assert.deepEqual(await readControls(DB,start),{focus:"all",tuning:startState().values,models:null});
 await saveFocus(DB,"pools");await selfCare({DB},start);
 const c=await readControls(DB,start);assert.equal(c.focus,"pools");assert.ok(KNOBS.review_timeout.values.includes(c.tuning.review_timeout));
 const care=await careSnapshot(DB);assert.equal(care.experiments[0].outcome,"running");
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0];
 const html=runInNewContext(script.split("document.addEventListener('click'")[0]+"\n[carePanel(care),carePanel(null)]",{care,matchMedia:()=>({matches:false})});
 assert.match(html[0],/Attesa massima[\s\S]*In prova/);assert.ok(!/undefined|NaN/.test(html.join("")));
});
test("the daily review picks the next trial from the list, without touching the one in progress",async()=>{
 const DB=database(),env={DB,AION_TUNING:{}},now=start+5*hour;
 await selfCare(env,start);
 const running=()=>JSON.parse(DB.sql.prepare("SELECT body FROM self_tuning").get().body).trial,first=running();
 assert.equal(first.by,"list");
 const metric="pagamenti_verificati",engines=async()=>({status:"ready",providers:[],left:{}});
 const answer=(prova,critic="cloudflare:y")=>async task=>{
  assert.match(task,/prove_possibili/);assert.doesNotMatch(task,/"regolazione":"review_timeout","valore":30/);
  return {status:"reviewed_proposal",final:JSON.stringify({proposte:[{misura:metric,valore:0,direzione:"su",problema:"Nessun pagamento",azione:"Cercare altrove",verifica:"Un pagamento"}],prossima_prova:prova}),trace:[{role:"solver",status:"ok",provider:"groq:x"},{role:"critic",status:"ok",provider:critic}]}};
 // An engine that checks its own answer chooses nothing, and the review is tried again.
 const alone=await dailyReview(env,now-hour,{engines,work:answer({regolazione:"exploration",valore:.75,perche:"x"},"groq:x")});
 assert.equal(alone.status,"failed");assert.equal(alone.trial,null);assert.equal((await careSnapshot(DB)).wish,null);
 const r=await dailyReview(env,now,{engines,work:answer({regolazione:"exploration",valore:"0.4",perche:"Poche offerte nuove"})});
 assert.equal(r.status,"done");assert.equal(r.trial.value,.4);assert.deepEqual(running(),first);
 const {wish}=await careSnapshot(DB);assert.equal(wish.value,"0.4");assert.deepEqual(wish.engines,["groq","cloudflare"]);
 // The trial in progress ends without enough data after three days; the chosen one follows it.
 await tuneRound(DB,start+4*day);
 assert.equal(running().knob,"exploration");assert.equal(running().value,.4);assert.equal(running().by,"review");
 const after=await careSnapshot(DB);assert.equal(after.wish,null);assert.equal(after.experiments[0].by,"review");assert.equal(after.experiments[1].by,"list");
 // An answer outside the list, or against Mirko's rules, chooses nothing.
 const open=openTrials(startState(),now);
 for(const p of [undefined,{regolazione:"review_timeout",valore:5,perche:"x"},{regolazione:"spesa",valore:1,perche:"x"},{regolazione:"exploration",valore:.4},{regolazione:"exploration",valore:.4,perche:"Serve un abbonamento"}])
  assert.equal(acceptTrial({prossima_prova:p},open),null);
});
