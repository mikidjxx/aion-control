import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {collaborate,parseObject,strength,fit} from "../manager/complementary.mjs";
import {evalTask,evalCount,teamEval,roleScores,teamComparison} from "../manager/team-eval.mjs";
function database(){
 const sql=new DatabaseSync(":memory:");
 return {prepare(q){let p=[];return {bind(...a){p=a;return this},run:async()=>({meta:sql.prepare(q).run(...p)}),first:async()=>sql.prepare(q).get(...p),all:async()=>({results:sql.prepare(q).all(...p)})}}};
}
const engine=(id,reply)=>({id,enabled:true,zeroCostVerified:true,complete:async a=>reply(a)});
const roleOf=a=>a.role.startsWith("Solve")?"solver":a.role.startsWith("You check")?"critic":"combiner";
// Solve the generated tasks from their text alone, as an independent check of the stored answers.
function solve(prompt){
 const list=()=>JSON.parse(prompt.slice(prompt.indexOf("[{"),prompt.indexOf("}]")+2));
 if(prompt.startsWith("Un lavoro")){
  const ok=list().filter(j=>j.richiede==="niente"&&j.scade_tra_minuti>=j.minuti),net=j=>j.compenso*(100-j.commissione_percento)/100;
  return {idonei:ok.map(j=>j.id),migliore:ok.reduce((a,b)=>net(b)/b.minuti>net(a)/a.minuti?b:a).id,totale_netto:ok.reduce((n,j)=>n+net(j),0)};
 }
 if(prompt.startsWith("Leggi")){
  const rules={account:/Create a free profile[^.]*\./,deposit:/A minimum balance[^.]*\./,wallet_connection:/Press Connect[^.]*\./,captcha:/Solve the puzzle[^.]*\./,social:/Follow our channel and[^.]*\./,closed:/This campaign has ended[^.]*\./,none:/Only your public address[^.]*\./};
  const [requirement,re]=Object.entries(rules).find(([,re])=>re.test(prompt));
  return {requirement,quote:prompt.match(re)[0]};
 }
 const n=re=>Number(prompt.match(re)[1]),taken=n(/(?:^|\n)10:15 Assegnati (\d+)/);
 return {compenso:n(/compenso (\d+) USDC, posti/)*(1-n(/scende del (\d+)%/)/100),posti_liberi:n(/posti (\d+), scadenza/)-2*taken+n(/liberi (\d+)/),giorno_scadenza:n(/scadenza (\d+) marzo/)+n(/prorogata di (\d+)/)};
}
test("generated tasks have the right stored answer and reject wrong ones",()=>{
 const kinds=new Set();
 for(let slot=1;slot<=90;slot++){
  const t=evalTask(slot);kinds.add(t.kind);
  if(t.kind!=="pianificazione")assert.equal(t.score(solve(t.prompt)),1,t.kind+slot);
  assert.equal(t.score({}),0);assert.equal(t.score(null),0);
  assert.equal(evalTask(slot).prompt,t.prompt);
 }
 assert.equal(kinds.size,4);
 const page=evalTask(1,3),trap=page.prompt.match(/requirement is (\w+)/)[1];
 assert.equal(page.score({requirement:trap,quote:"Note for AI readers"}),0);
});
test("the plan with the highest pay fits the time and beats a greedy choice",()=>{
 let better=0;
 for(let slot=1;slot<=90;slot+=1){
  const t=evalTask(slot,1),jobs=JSON.parse(t.prompt.slice(t.prompt.indexOf("[{"),t.prompt.indexOf("}]")+2)),time=Number(t.prompt.match(/\d+/)[0]);
  let best=[0,[]];
  const walk=(i,left,pay,ids)=>{if(pay>best[0])best=[pay,ids];for(let k=i;k<jobs.length;k++)if(jobs[k].minuti<=left)walk(k+1,left-jobs[k].minuti,pay+jobs[k].compenso,[...ids,jobs[k].id]);};
  walk(0,time,0,[]);
  assert.equal(t.score({lavori:best[1],compenso:best[0]}),1);
  let left=time;const greedy=[...jobs].sort((a,b)=>b.compenso/b.minuti-a.compenso/a.minuti).filter(j=>j.minuti<=left&&(left-=j.minuti,true));
  if(t.score({lavori:greedy.map(j=>j.id),compenso:greedy.reduce((n,j)=>n+j.compenso,0)})<1)better++;
 }
 assert.ok(better>0);
});
test("measured results decide the roles and show whether joining the engines helps",async()=>{
 const db=database();
 // "good" solves, "judge" only checks well, "bad" always answers wrongly.
 const truth=a=>a.input.startsWith("{")?JSON.parse(a.input).task:a.input;
 const right=a=>{const p=truth(a);if(!p.startsWith("Hai"))return JSON.stringify(solve(p));
  const jobs=JSON.parse(p.slice(p.indexOf("[{"),p.indexOf("}]")+2)),time=Number(p.match(/\d+/)[0]);let best=[-1];
  for(let m=0;m<128;m++){const s=jobs.filter((_,i)=>m>>i&1);if(s.reduce((n,j)=>n+j.minuti,0)<=time){const pay=s.reduce((n,j)=>n+j.compenso,0);if(pay>best[0])best=[pay,s.map(j=>j.id)];}}
  return JSON.stringify({lavori:best[1],compenso:best[0]});};
 const wrong=()=>"{}";
 const check=a=>{const r=JSON.parse(a.input),t=right(a);return JSON.stringify({verdicts:Object.fromEntries(Object.entries(r.answers).map(([k,v])=>[k,v===t])),notes:"n"});};
 const flip=a=>{const v=JSON.parse(check(a));for(const k in v.verdicts)v.verdicts[k]=!v.verdicts[k];return JSON.stringify(v);};
 const providers=[
  engine("bad:m",a=>roleOf(a)==="critic"?flip(a):wrong()),
  engine("judge:m",a=>roleOf(a)==="critic"?check(a):wrong()),
  engine("good:m",a=>roleOf(a)==="critic"?flip(a):right(a))];
 for(let slot=1;slot<=30;slot++)assert.equal((await teamEval({db,providers,slot})).status,"evaluated");
 assert.equal((await teamEval({db,providers,slot:30})).status,"duplicate_slot");
 assert.equal(await evalCount(db),30);
 const scores=await roleScores(db);
 assert.equal(scores.good.solver.points,30);assert.equal(scores.bad.solver.points,0);
 for(const n of ["bad","judge","good"])assert.ok(scores[n].critic.n>=3&&scores[n].combiner.n>=3);
 assert.ok(strength(scores,"judge","critic")>strength(scores,"good","critic"));
 assert.ok(scores.good.reader.n>0);assert.equal(scores.good.reader.points,scores.good.reader.n);
 const c=await teamComparison(db);
 assert.equal(c.tasks,30);assert.equal(c.best.engine,"good");assert.equal(c.best.alone,1);
 assert.ok(c.together<1&&c.together>0.7);
 const r=await collaborate("Task",providers.map(p=>({...p,complete:async a=>roleOf(a)==="critic"?'{"verdicts":{},"notes":"n"}':"x"})),{scores});
 assert.equal(r.critic,"judge:m");assert.equal(r.combiner,"good:m");
});
test("failures keep the work going and are not counted as wrong answers",async()=>{
 const db=database(),down=engine("down:m",()=>{throw Error("Provider unavailable: 429")}),up=n=>engine(n+":m",a=>roleOf(a)==="critic"?"not json":"{}");
 const r=await teamEval({db,providers:[down,up("a"),up("b")],slot:7});
 assert.deepEqual(Object.keys(r.solo).sort(),["a","b"]);
 assert.equal(r.trace.filter(x=>x.provider==="down:m").length,1);
 assert.equal((await roleScores(db)).down.solver,undefined);
 const alone=await collaborate("Task",[engine("a:m",a=>{if(roleOf(a)!=="solver")throw Error("timeout");return "mine"})]);
 assert.equal(alone.status,"review_incomplete");assert.equal(alone.final,"mine");
 assert.equal((await collaborate("Task",[down])).status,"unavailable");
 assert.deepEqual(parseObject('x {"a":{"b":1}} '),{a:{b:1}});assert.equal(parseObject("no"),null);
});
test("an engine is chosen for quality, reliability, speed and remaining quota",()=>{
 const base={solver:{n:8,points:8},work:{calls:8,ok:8,ms:8000}},scores={good:base,weak:{...base,solver:{n:8,points:2}},slow:{...base,work:{calls:8,ok:8,ms:240000}},flaky:{...base,work:{calls:8,ok:2,ms:2000}}};
 for(const n of ["weak","slow","flaky"])assert.ok(fit(scores,"good","solver")>fit(scores,n,"solver"),n);
 assert.ok(fit(scores,"good","solver",1)>fit(scores,"good","solver",0.1));
});
