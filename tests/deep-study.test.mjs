import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {CRAFTS,craftAt,deepStudy,defectsOf,proven,findingOf,verdictsOf} from "../src/deep-study.mjs";
import {pickSecond} from "../manager/cloud-providers.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {ensureAccounting} from "../manager/accounting.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {meter} from "../src/usage-meter.mjs";
const start=Date.now(),quote="The programme pays 20 USDC for each accepted report";
const html="<html><body><p>"+quote+", and agents may take part.</p><p>"+"Rules and terms of the programme. ".repeat(20)+"</p></body></html>";
async function setup(names=["sealion","cloudflare"]){
 const DB=database();await ensureInfrastructure(DB);await ensureAccounting(DB);await syncIntegrationKnowledge(DB);await syncContracts(DB);
 DB.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='active' WHERE provider IN ("+names.map(n=>"'"+n+"'")+")");
 return DB;
}
// Engines answer by step; every request moves the clock on, as real work does.
function world({step=4000,refuse=false,search=200,critic,llama=200,models=["m","aisingapore/SEA-Guard","aisingapore/Llama-SEA-LION-v3.5-70B-R"]}={}){
 const w={at:start,asked:[],sent:[],n:0};w.clock=()=>w.at;w.sleep=async ms=>{w.at+=ms};
 const answer=(engine,role,input)=>{
  w.at+=step;w.asked.push(engine);const x=JSON.parse(input);
  if(/Controlla i fatti/.test(role)){w.critic??=engine;if(critic==="silent")return "";return JSON.stringify({verdicts:x.fatti.map(f=>({supported:!refuse||/corretto/.test(f.fatto),why:"il testo non lo dice"}))})}
  if(/Un controllo ha respinto/.test(role))return JSON.stringify({useful:true,fact:"Fatto corretto secondo il testo della pagina.",quote});
  if(/Leggi il testo/.test(role)){w.reader??=engine;return JSON.stringify({useful:true,fact:"Il programma paga 20 USDC per ogni segnalazione accettata.",quote})}
  const q="Domanda numero "+ ++w.n+" sul campo";
  return JSON.stringify({lesson:"Cercare prima i programmi che dichiarano il compenso.",question:q,searches:["paid agent programme "+w.n,"programmi pagati agenti "+w.n]});
 };
 w.fetcher=async(u,o={})=>{
  const url=new URL(u);w.sent.push([url.hostname,o.method??"GET"]);
  if(url.hostname==="api.keenable.ai"){w.at+=500;return search===200?Response.json({results:Array.from({length:3},(_,i)=>({url:"https://site"+w.n+i+".example.org/p",title:"Pagina"}))}):new Response("",{status:search})}
  if(url.pathname==="/v1/models"){w.lists=(w.lists??0)+1;return Response.json({data:models.map(id=>({id}))})}
  if(/sea-?lion/.test(url.hostname)){const b=JSON.parse(o.body),two=/Llama/.test(b.model);if(!two&&w.limited)return new Response("",{status:429});if(two){w.llama=(w.llama??0)+1;if(llama!==200)return new Response("",{status:llama})}
   return Response.json({choices:[{message:{content:(two?"<think>vediamo</think>":"")+answer(two?"sealion-second":"sealion",b.messages[0].content,b.messages[1].content)}}],usage:{total_tokens:100}})}
  w.at+=500;return new Response(html,{headers:{"Content-Type":"text/html"}});
 };
 w.env=DB=>({DB,AION_D1_ROUTING:"yes",AION_SHARED_MEMORY:"yes",AION_CF_FREE_VERIFIED:"true",AION_AI_MODEL:"@cf/openai/gpt-oss-20b",SEALION_API_KEY:"t",AION_SEALION_MODEL:"m",AION_SEALION_FREE_VERIFIED:"true",
  AI:{run:async(model,input)=>input.text?{data:input.text.map(()=>[1,.5,-.2])}:{choices:[{message:{content:answer("cloudflare",input.messages[0].content,input.messages[1].content)}}],usage:{total_tokens:100}}}});
 return w;
}
test("a session goes on with useful steps for at least a minute and inside the limits",async()=>{
 const DB=await setup(),w=world(),counted=meter(DB);
 const r=await deepStudy(w.env(counted),"Sceneggiatore",{area:"studio",begun:start-8000,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.status,"learned",JSON.stringify(r));assert.ok(r.seconds>=60&&r.seconds<=135,String(r.seconds));
 assert.ok(r.rounds>=2);assert.equal(new Set(r.questions).size,r.questions.length,"never the same question twice");
 assert.ok(w.reader!==w.critic,"a different engine checks");
 assert.ok(counted.used.queries<=30,String(counted.used.queries));
 assert.ok(w.sent.every(([h,m])=>m==="GET"||["api.keenable.ai","api.sea-lion.ai"].includes(h)));
 const usage=DB.sql.prepare("SELECT SUM(ok) ok,SUM(failed) failed,SUM(measured) measured FROM ai_daily_usage").get();
 assert.equal(DB.sql.prepare("SELECT SUM(used) n FROM provider_quota").get().n,r.steps,"unused reservations are given back");
 assert.equal(usage.ok,r.steps);assert.equal(usage.failed,0);assert.equal(usage.measured,r.steps);
 assert.ok(DB.sql.prepare("SELECT COUNT(*) n FROM ai_shared_memory WHERE kind='mestiere'").get().n>=r.rounds);
 // A caller that already used many queries still ends inside the limit.
 const busy=meter(DB),x=world();busy.used.queries=36;
 await deepStudy(x.env(busy),"Montatore",{begun:start,fetcher:x.fetcher,clock:x.clock,sleep:x.sleep});
 assert.ok(busy.used.queries<=47,String(busy.used.queries));
 // The next session takes up the question this one left.
 const next=JSON.parse(DB.sql.prepare("SELECT next FROM agent_study WHERE area='Sceneggiatore:studio'").get().next)[0].question;
 const again=await deepStudy(w.env(DB),"Sceneggiatore",{begun:w.at-50000,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(again.questions[0],next);
});
test("agents study the crafts of the studio in turn, and each fact names its role",async()=>{
 const turns=[];for(let five=0;five<8;five++)for(const m of [0,2,4])turns.push(craftAt((five*5+m)*60000));
 for(const c of CRAFTS)assert.equal(turns.filter(x=>x===c).length,3,c);
 assert.ok(turns.every((c,i)=>c!==turns[i+1]));
 const DB=await setup(),w=world(),r=await deepStudy(w.env(DB),"Crypto Work",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.craft,craftAt(start));assert.equal(DB.sql.prepare("SELECT area FROM agent_study").get().area,r.craft+":studio");
 assert.ok(DB.sql.prepare("SELECT text FROM ai_shared_memory").all().every(x=>x.text.startsWith(r.craft+": ")));
 await deepStudy(w.env(DB),"Technology Scout",{begun:w.at,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.ok(DB.sql.prepare("SELECT 1 FROM agent_study WHERE area='Technology Scout:work'").get());
});
test("a session followed closely by another begins no step after its latest moment",async()=>{
 const w=world({step:9000});
 const r=await deepStudy(w.env(await setup()),"Crypto Work",{begun:start,latest:70000,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.ok(r.seconds>=60&&r.seconds<=90,String(r.seconds));
});
test("a refused finding is corrected and checked again before it is learned",async()=>{
 const DB=await setup(),w=world({refuse:true});
 const r=await deepStudy(w.env(DB),"Test & Earn",{begun:start-45000,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.rounds,1);assert.equal(r.corrected,1);assert.equal(r.verified,1);assert.equal(r.refused,3);
 assert.deepEqual(DB.sql.prepare("SELECT text FROM ai_shared_memory").all().map(x=>/corretto/.test(x.text)),[true]);
});
test("with SEA-LION alone its second model checks, and both share one limit",async()=>{
 const DB=await setup(["sealion"]),w=world();
 const r=await deepStudy(w.env(DB),"Montatore",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.status,"learned",JSON.stringify(r));assert.equal(w.critic,"sealion-second");assert.equal(r.second.ok,w.llama);assert.equal(w.lists,1);
 assert.ok(r.facts.every(f=>f.by==="sealion"&&f.checked_by==="sealion-second"));
 assert.deepEqual(DB.sql.prepare("SELECT provider,SUM(used) AS used FROM provider_quota GROUP BY provider").all().map(x=>({...x})),[{provider:"sealion",used:r.steps}]);
 // Another engine that is awake checks first.
 const x=world();await deepStudy(x.env(await setup()),"Montatore",{begun:start,fetcher:x.fetcher,clock:x.clock,sleep:x.sleep});
 assert.equal(x.critic,"cloudflare");assert.equal(x.llama,undefined);
 // If the first check fails, the second model takes over in the same session.
 const y=world({critic:"cloudflare-silent"}),e=y.env(await setup());e.AI={run:async()=>{throw Error("down")}};
 assert.equal((await deepStudy(e,"Montatore",{begun:start,fetcher:y.fetcher,clock:y.clock,sleep:y.sleep})).status,"learned");
});
test("a request for payment by either model switches the engine off",async()=>{
 const DB=await setup(["sealion"]),w=world({llama:402});
 await deepStudy(w.env(DB),"Montatore",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(w.llama,1);assert.deepEqual({...DB.sql.prepare("SELECT enabled,status FROM ai_infrastructure WHERE provider='sealion'").get()},{enabled:0,status:"billing_blocked"});
});
test("a limit reached by the first model stops the second one too",async()=>{
 const DB=await setup(),w=world({critic:"silent"});w.limited=true;
 await deepStudy(w.env(DB),"Montatore",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.ok(w.asked.length>0);assert.equal(w.llama,undefined);
 assert.equal(DB.sql.prepare("SELECT reason FROM ai_provider_backoff WHERE provider='sealion'").get().reason,"rate_limit");
});
test("the second model is one the key may use, of another family when there is one",async()=>{
 const first="aisingapore/Qwen-SEA-LION-v5-27B",old="aisingapore/Qwen-SEA-LION-v4.5-27B-IT",gemma="aisingapore/Gemma-SEA-LION-v4-27B-IT";
 assert.equal(pickSecond([first,old,"aisingapore/Gemma-SEA-LION-Guard-v2-31B",gemma],first),gemma);
 assert.equal(pickSecond([first,old,"aisingapore/SEA-LION-ModernBERT-Embedding-600M"],first),old);
 assert.equal(pickSecond([first,"aisingapore/SEA-Guard",null],first),null);
 const w=world({models:["m"]}),r=await deepStudy(w.env(await setup(["sealion"])),"Montatore",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.verified,0);assert.equal(r.second.error,"no_second_model");assert.equal(w.lists,1);
});
test("nothing is learned without a second opinion, and the first model is not sent to rest",async()=>{
 const DB=await setup(["sealion"]),w=world({llama:404});
 const r=await deepStudy(w.env(DB),"Survey Agent",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.verified,0);assert.equal(r.status,"studied");assert.equal(w.llama,1);
 assert.deepEqual(r.second,{ok:0,failed:1,model:"aisingapore/Llama-SEA-LION-v3.5-70B-R",error:"Provider unavailable: 404"});
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM ai_provider_backoff").get().n,0);assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM ai_engine_streaks").get().n,0);
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM sqlite_master WHERE name='ai_shared_memory'").get().n,0);
});
test("it stops by itself when the search is down, engines are missing or queries run out",async()=>{
 const w=world({search:429});let r=await deepStudy(w.env(await setup()),"Crypto Work",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.stop,"search_unavailable");
 r=await deepStudy(w.env(await setup([])),"Crypto Work",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.status,"not_started");assert.equal(r.stop,"no_engine");
 const DB=meter(await setup());DB.used.queries=42;
 assert.equal((await deepStudy(w.env(DB),"Crypto Work",{fetcher:w.fetcher})).status,"no_room");
 assert.equal((await deepStudy({...w.env(DB),AION_PAUSED:"true"},"Crypto Work")).status,"disabled");
});
test("every outside request counts, redirects included",async()=>{
 const w=world({step:300});let n=26;
 const fetcher=async(u,o)=>{n++;const url=new URL(u);
  if(url.hostname.startsWith("site")&&!url.pathname.startsWith("/p/"))return new Response("",{status:302,headers:{Location:url.pathname==="/p"?"/q":"/p/end"}});
  return w.fetcher(u,o)};
 const r=await deepStudy(w.env(await setup()),"Crypto Work",{begun:start,fetched:26,fetcher,clock:w.clock,sleep:w.sleep});
 assert.ok(n<=50&&n>30,String(n));assert.equal(r.stop,"request_limit");
});
test("the daily allowance of an engine also counts the calls of the session itself",async()=>{
 const DB=await setup(["cloudflare"]),w=world(),day=new Date(start).toISOString().slice(0,10);
 DB.sql.prepare("INSERT INTO ai_daily_usage VALUES('cloudflare',?,100,0,NULL,6400,100)").run(day);
 DB.sql.prepare("INSERT INTO provider_quota VALUES('cloudflare',?,100,0,0)").run(day);
 const env=w.env(DB),run=env.AI.run;env.AI.run=async(m,i)=>{const r=await run(m,i);return i.text?r:{...r,usage:{total_tokens:100,neurons:70}}};
 await deepStudy(env,"Crypto Work",{begun:start,fetcher:w.fetcher,clock:w.clock,sleep:w.sleep});
 const {neurons}=DB.sql.prepare("SELECT neurons FROM ai_daily_usage").get();
 assert.ok(neurons>6400&&neurons<=6900,String(neurons));
});
test("invented quotes and incomplete checks are refused",()=>{
 assert.equal(findingOf(JSON.stringify({useful:true,fact:"La pagina non contiene informazioni sul compenso.",quote}),quote),null);
 assert.throws(()=>findingOf(JSON.stringify({useful:true,fact:"Un fatto inventato di sana pianta.",quote:"words that are not on the page"}),quote),/unsupported_evidence/);
 assert.equal(findingOf('{"useful":false}',quote),null);
 assert.throws(()=>verdictsOf('{"verdicts":[{"supported":true}]}',2),/invalid_response/);
});
test("a role studies what its latest practice got wrong, and keeps the answers as techniques",async()=>{
 const DB=await setup(),w=world(),bad="Il gancio descrive un'azione invece di promettere un mistero.",seen=[];
 assert.deepEqual(defectsOf([{defects:JSON.stringify(["Le parole sono 97: ne servono da 165 a 205.","Troppi effetti sonori: 5 su 5 battute.",bad,bad])},{defects:null},{defects:"broken"}]),[bad]);
 DB.sql.prepare("INSERT INTO studio_training(role,kind,started_at,seconds,rounds,detail) VALUES('ricercatore','practice',1,60,2,?)").run(JSON.stringify({defects:[bad]}));
 DB.sql.exec("CREATE TABLE IF NOT EXISTS agent_study(area TEXT PRIMARY KEY,next TEXT,asked TEXT NOT NULL DEFAULT '[]',lessons TEXT NOT NULL DEFAULT '[]',sessions INTEGER NOT NULL DEFAULT 0,verified INTEGER NOT NULL DEFAULT 0,refused INTEGER NOT NULL DEFAULT 0,updated_at INTEGER NOT NULL) WITHOUT ROWID");
 DB.sql.prepare("INSERT INTO agent_study VALUES('Ricercatore:studio',?,'[]','[]',1,0,0,0)").run(JSON.stringify([{question:"Quale battito cardiaco è sicuro per chi guarda?",searches:["safe heart rate viewers"]}]));
 const fetcher=async(u,o)=>{if(/sea-?lion/.test(String(u))&&o?.body)seen.push(JSON.parse(o.body).messages);return w.fetcher(u,o)};
 const r=await deepStudy(w.env(DB),"Ricercatore",{begun:start,fetcher,clock:w.clock,sleep:w.sleep});
 assert.equal(r.status,"learned");assert.equal(r.from_defects,1);assert.ok(!r.questions.some(q=>/cardiaco/.test(q)),"a question that drifted away is dropped");
 assert.match(r.lesson,/^Tecnica: /);assert.deepEqual([r.lesson,"Ricerca: x",null,"Mostra un gesto."].map(proven),[false,false,false,true],"on trial: the roles do not get it as a rule");
 const first=seen.find(m=>/Proponi una domanda/.test(m[0].content));assert.deepEqual(JSON.parse(first[1].content).difetti_recenti,[bad]);
 assert.ok(DB.sql.prepare("SELECT kind,text FROM ai_shared_memory").all().every(x=>x.kind==="tecnica"&&x.text.startsWith("Ricercatore: ")));
});

test("a recovered one-request-per-minute engine is used for work rather than reported asleep",async()=>{
 const DB=await setup(["zai"]),w=world(),day=new Date(start).toISOString().slice(0,10);
 // Keep this one-RPM regression inside a single UTC minute, independent of CI start time.
 w.at=Math.floor(start/60000)*60000+1000;
 DB.sql.prepare("INSERT INTO ai_daily_usage VALUES('zai',?,1,5,NULL,NULL,0)").run(day);
 const e={...w.env(DB),ZAI_API_KEY:"test",AION_ZAI_FREE_VERIFIED:"true"};
 let attempted=0;
 const r=await deepStudy(e,"Montatore",{begun:w.at,fetcher:async(u,o)=>{
  if(new URL(u).hostname.includes("z.ai")){
   attempted++;
   return Response.json({choices:[{message:{content:JSON.stringify({question:"Come valutare la qualità del montaggio?",searches:["film editing quality criteria","criteri qualità montaggio video"]})}}]});
  }
  return w.fetcher(u,o);
 },clock:w.clock,sleep:w.sleep});
 assert.equal(attempted,1,JSON.stringify(r));
 assert.equal(r.steps,1);
 assert.equal(DB.sql.prepare("SELECT used FROM provider_quota WHERE provider='zai'").get().used,1);
});
