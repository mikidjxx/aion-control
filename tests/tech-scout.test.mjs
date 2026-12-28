import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {runInNewContext} from "node:vm";
import {database} from "./helpers/d1.mjs";
import {VIDEO,RULED_OUT,CONDITIONS,videoBrief,judgedVideo,OPEN_TASKS,openRound,readOpen,SEARCHES,LISTS,readCatalog,catalogRound,judged,readList,assessService,chooseModels,freeModels,modelRound,nextExam,readChoice,serviceBrief,serviceRound,techRound,techSnapshot,MODEL_MINUTE,SERVICE_MINUTE} from "../src/tech-scout.mjs";
import {readControls,CARE_MINUTE} from "../src/self-care.mjs";
import {SCOUT_MINUTES} from "../src/work-scout.mjs";
import {PLACE_MINUTES} from "../src/work-places.mjs";
import worker,{LEARNING_MINUTE,REVIEW_MINUTE} from "../src/worker.mjs";
import {agentReviewProviders} from "../manager/routes.mjs";
import {openrouterFree} from "../manager/cloud-providers.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {evalTask} from "../manager/team-eval.mjs";
const now=Date.parse("2026-12-25T10:47:00Z"),hour=3600000,day=24*hour;
const entry=(id,x={})=>({id,context_length:64000,pricing:{prompt:"0",completion:"0"},architecture:{output_modalities:["text"]},...x});
const row=(id,marks=[],x={})=>({id,listed:1,marks,ms:1000,examined_at:marks.length?now-2*day:null,found_at:1,...x});
test("only models that cost nothing enter the register",()=>{
 const list=[entry("a/good:free"),entry("a/paid"),entry("a/hidden:free",{pricing:{prompt:"0.1",completion:"0"}}),entry("a/noprice:free",{pricing:undefined}),entry("~a/alias:free"),entry("a/image:free",{architecture:{output_modalities:["image"]}}),entry("a/short:free",{context_length:4000})];
 assert.deepEqual(freeModels({data:list}).map(m=>m.id),["a/good:free"]);assert.deepEqual(freeModels({}),[]);
 assert.deepEqual(readChoice('["a/good:free","a/paid","x"]'),["a/good:free"]);assert.equal(readChoice("broken"),null);assert.equal(readChoice('["a/paid"]'),null);
});
test("the best measured models are used, and one that left the free list goes at once",()=>{
 const [d1,d2,d3]=openrouterFree,models=[row(d1),row(d2),row(d3,[0,0]),row("n/best:free",[1,1,1,.5]),row("n/quick:free",[1,1,1]),row("n/bad:free",[0,.5,0,.5]),row("n/absent:free",[1,null,null,null])];
 assert.deepEqual(chooseModels(models),["n/best:free",d1,d2],"three exercises are not enough, silence counts as zero");
 models[0].listed=0;assert.deepEqual(chooseModels(models),["n/best:free",d2]);
 assert.deepEqual(chooseModels([]),[...openrouterFree]);
 assert.equal(nextExam([row("n/x:free"),row(d1)],now).id,d1,"the ones in use come first");
 assert.equal(nextExam([row("n/x:free",[0,0]),row("n/y:free",[1,1,1,1],{examined_at:now-hour})],now),null);
 assert.equal(nextExam([row("n/x:free",[0,0],{examined_at:now-15*day})],now).id,"n/x:free");
});
async function live(){
 const DB=database();await ensureInfrastructure(DB);await syncContracts(DB);
 DB.sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='active' WHERE provider='openrouter'");
 const observe=t=>{
  const used=DB.sql.prepare("SELECT used FROM provider_quota WHERE provider='openrouter' AND day=?").get(new Date(t).toISOString().slice(0,10))?.used??0,at=new Date(t-1000).toISOString();
  DB.sql.prepare("INSERT OR REPLACE INTO ai_quota_observations(provider,status,checked_at,used,daily_limit,remaining) VALUES('openrouter','observed',?,?,50,?)").run(at,used,50-used);
  DB.sql.prepare("INSERT OR REPLACE INTO ai_observation_base(provider,checked_at,local_used) VALUES('openrouter',?,?)").run(at,used);
 };
 return {DB,observe,env:{DB,AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_OPENROUTER_FREE_VERIFIED:"true",OPENROUTER_API_KEY:"k"}};
}
test("a new free model is examined, adopted by the engines and never paid for",async()=>{
 const {DB,observe,env}=await live(),sent=[];
 // "n/smart" always answers right, the others never answer.
 const answers=new Map();
 const fetcher=async(url,o)=>{
  if(url.endsWith("/models"))return Response.json({data:[entry("n/smart:free"),entry("n/silent:free")]});
  const b=JSON.parse(o.body);sent.push(b);
  assert.deepEqual(b.provider.max_price,{prompt:0,completion:0});assert.match(b.model,/:free$/);
  return b.model==="n/smart:free"?Response.json({choices:[{message:{content:answers.get(b.messages[1].content)??"{}"}}]}):new Response("",{status:429});
 };
 // The right answers, found by asking the exercise itself for its score.
 const solve=t=>{for(const m of t.prompt.matchAll(/Testo: ([\s\S]*?)\nRispondi/g))for(const q of m[1].split(/(?<=\.) /))for(const r of ["none","account","deposit","wallet_connection","captcha","social","closed"])if(t.score({requirement:r,quote:q})===1)return JSON.stringify({requirement:r,quote:q});return null};
 for(let e=0;e<12;e++){const t=evalTask(1000003+Math.floor(now/(28*day))*100+e,e),a=solve(t);if(a)answers.set(t.prompt,a)}
 let r;
 for(let i=0;i<12;i++){const t=now+i*hour;observe(t);r=await modelRound(env,{fetcher,now:t})}
 assert.equal(sent.length,DB.sql.prepare("SELECT SUM(exams) n FROM tech_models").get().n);assert.ok(sent.length>=4);
 const silent=DB.sql.prepare("SELECT * FROM tech_models WHERE id='n/silent:free'").get();
 assert.equal(silent.exams,2,"two silences are enough");assert.equal(silent.last_error,"Provider unavailable: 429");
 assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM ai_provider_backoff WHERE provider='openrouter'").get().n,0,"a failing new model never stops the engine");
 DB.sql.exec("UPDATE tech_models SET marks='[1,1,1,1]' WHERE id='n/smart:free'");observe(now+13*hour);
 r=await modelRound(env,{fetcher,now:now+13*hour});assert.deepEqual(r.using,["n/smart:free"]);
 const {models}=await readControls(DB,now);assert.deepEqual(models,["n/smart:free"]);
 const p=agentReviewProviders({...env,AION_FREE_MODELS:models},"Crypto Work",async(u,o)=>{sent.push(JSON.parse(o.body));return Response.json({choices:[{message:{content:"ok"}}]})}).find(p=>p.id.startsWith("openrouter"));
 await p.complete({role:"r",input:"i"});assert.deepEqual(sent.at(-1).models,["n/smart:free"]);
 const s=await techSnapshot(DB);assert.equal(s.models[0].using,true);assert.equal(s.models[0].id,"n/smart:free");
 // A broken catalogue changes nothing.
 observe(now+14*hour);await modelRound(env,{fetcher:async()=>new Response("",{status:500}),now:now+14*hour});
 assert.deepEqual((await readControls(DB,now)).models,["n/smart:free"]);
 // When the last chosen model is no longer free and nothing replaces it, the engine goes back to its own list.
 observe(now+15*hour);r=await modelRound(env,{fetcher:async(u,o)=>u.endsWith("/models")?Response.json({data:[entry("n/other:free")]}):fetcher(u,o),now:now+15*hour});
 assert.deepEqual(r.using,[]);assert.equal((await readControls(DB,now)).models,null);
 // Without a fresh view of the allowance there is no exam.
 const n=sent.length;await modelRound(env,{fetcher,now:now+3*day});assert.equal(sent.length,n);
});
const page="<h1>Fetchly</h1><p>Turn any page into clean text with one HTTP request for your agents. "+"Simple and fast. ".repeat(12)+"The free plan includes 1,000 requests every month, forever. No credit card required.</p>";
test("a service is useful only when it stays free, asks no card and its page proves it",()=>{
 assert.equal(assessService(page),null);
 const say=x=>assessService("A useful API for agents. ".repeat(12)+x)?.reason??null;
 assert.equal(say("Plans start at $20."),"not_free");assert.equal(say("Free plan. A credit card is required to start."),"card_required");
 assert.equal(say("Free plan for personal use only."),"private_use_only");assert.equal(say("Free plan, commercial use not allowed."),"private_use_only");assert.equal(say("Free plan for commercial and personal use."),null);assert.equal(say("Free tier. Personal and commercial use allowed."),null);
 assert.equal(say("Start your free trial today."),"trial_only");assert.equal(say("Free tier, no credit card needed."),null);assert.equal(say("Open-source and $0 / month."),null);
 const b=serviceBrief({host:"f.dev",title:"F"},"The free plan includes 1,000 requests every month, forever."),ok={free:"permanent",access:"none",use:"page_reader",quote:"free plan includes 1,000 requests every month"};
 assert.equal(b.parse(JSON.stringify(ok)).use,"page_reader");
 for(const x of [{quote:"free for everybody always"},{use:"constructor"},{quote:"1,000 requests every month"},{free:"maybe"},{access:"any"}])assert.throws(()=>b.parse(JSON.stringify({...ok,...x})));
});
const listed=(...rows)=>"# List\n## Free LLM APIs\n| Service | Kind |\n"+rows.join("\n")+"\n## Guides\n- [Other](https://other.example.com)\n";
test("lists on GitHub give the official sites and leave out borrowed keys",()=>{
 const list=LISTS[0],text=listed("| [**Fetchly**](https://fetchly.example.com) | Always free | [proof](https://docs.fetchly.example.com/limits?x=1) |","| [Elsewhere](https://else.example.org/api) | Always free | [proof](https://blog.example.net/a) |",
  "| [Credit](https://credit.example.org) | One-time credit |","| [Pool](https://pool.example.org) | Always free, with shared API keys |","| [Copy](https://copy.example.org) | Always free unofficial ChatGPT |","| [Groq](https://console.groq.com) | Always free |","| [Local](http://10.0.0.1/) | Always free |");
 assert.deepEqual(readList(text,list),[{host:"fetchly.example.com",url:"https://docs.fetchly.example.com/limits",title:"Fetchly"},{host:"else.example.org",url:"https://else.example.org/api",title:"Elsewhere"}]);
 const api="### Music\nAPI | Description | Auth | HTTPS | CORS |\n| [Open](https://open.example.com/docs) | Data | No | Yes | Yes |\n| [Keyed](https://keyed.example.com) | Data | `apiKey` | Yes | No |\n";
 assert.deepEqual(readList(api,LISTS[1]).map(x=>x.host),["open.example.com"]);
 assert.equal(assessService("Free tier for everybody. ".repeat(12)+"A reverse-engineered ChatGPT API.").reason,"unofficial_access");
 assert.equal(assessService("Free tier for everybody. ".repeat(12)+"We detect leaked API keys."),null);
});
const quiet=(DB,at=now)=>{const put=DB.sql.prepare("INSERT OR REPLACE INTO tech_searches(query,read_at) VALUES(?,?)");for(const q of VIDEO)put.run("video:"+q,at)}; // The priority has had its turn.
test("lists and searches take turns, ten new sites at a time",async()=>{
 const DB=database(),env={DB},asked=[],review=async()=>null;
 const text=listed(...Array.from({length:14},(_,i)=>`| [S${i}](https://s${i}.example.com) | Always free |`));
 const fetcher=async url=>{asked.push(url);return url.includes("raw.githubusercontent.com")?new Response(text):url.includes("keenable")?Response.json({results:[{url:"https://found.example.org/",title:"Found"}]}):new Response(page)};
 const go=h=>{DB.sql.exec("UPDATE tech_finds SET next_check_at=9e15");return serviceRound(env,{fetcher,review,now:now+h*hour})};
 quiet(DB,now+8*hour);
 let r=await serviceRound(env,{fetcher,review,now});assert.equal(r.list,"github:"+LISTS[0][0]);assert.equal(r.added,10);assert.equal(r.read,3);
 r=await go(1);assert.equal(r.list,undefined);assert.equal(r.added,1);
 r=await go(2);assert.equal(r.list,"github:"+LISTS[1][0]);
 r=await go(3);assert.equal(r.list,undefined);assert.ok(r.search);
 for(const [name] of LISTS.slice(1))DB.sql.prepare("INSERT OR REPLACE INTO tech_searches(query,read_at) VALUES(?,?)").run("github:"+name,now);
 r=await go(8);assert.equal(r.list,"github:"+LISTS[0][0]);assert.equal(r.added,4,"only the sites not seen before");
 // An outage of the list, with nothing else to read, is a failure and is shown as one.
 DB.sql.exec("DELETE FROM tech_searches;DELETE FROM tech_finds");
 assert.equal((await techRound(env,"services",now+30*hour,{fetcher:async()=>new Response("",{status:503}),review})).status,"failed");
 DB.sql.prepare("INSERT OR REPLACE INTO tech_searches VALUES(?,?,14)").run("github:"+LISTS[0][0],now+31*hour);
 for(const [name] of LISTS.slice(1))DB.sql.prepare("INSERT OR REPLACE INTO tech_searches(query,read_at) VALUES(?,?)").run("github:"+name,now);
 const s=await techSnapshot(DB);assert.equal(s.lists.length,LISTS.length);assert.equal(s.lists[0].name,LISTS[0][0]);assert.equal(s.lists[0].found,14);
 assert.ok(asked.every(u=>u.startsWith("https://")));
});
test("services are searched, read and judged without an account or a payment",async()=>{
 const DB=database(),env={DB},calls=[];
 for(const [name] of LISTS)DB.sql.prepare("INSERT INTO tech_searches(query,read_at) VALUES(?,?)").run("github:"+name,now-hour); // Not their turn.
 quiet(DB);
 const fetcher=async(url,o)=>{
  calls.push([o.method??"GET",new URL(url).hostname]);
  if(url.includes("keenable"))return Response.json({results:[{url:"https://fetchly.example.com/pricing?ref=1",title:"Fetchly"},{url:"https://paid.example.org/",title:"Paid"},{url:"https://console.groq.com/docs",title:"Known"},{url:"https://dev.to/a",title:"Article"}]});
  if(url==="https://fetchly.example.com/pricing")return new Response("",{status:301,headers:{Location:"/pricing/"}});
  if(url.includes("loop"))return new Response("",{status:302,headers:{Location:"http://10.0.0.1/"}});
  return new Response(url.includes("paid")?"<p>"+"Costs $30 for each team. ".repeat(20)+"</p>":page);
 };
 const review=async(env,agent,brief,o)=>{assert.equal(o.steady,true);return {provider:"sealion",...brief.parse(JSON.stringify({free:"permanent",access:"account",use:"page_reader",quote:"The free plan includes 1,000 requests every month"}))}};
 const r=await techRound(env,"services",now,{fetcher,review});
 assert.equal(r.status,"research_complete");assert.equal(r.added,2);assert.equal(r.read,2);assert.equal(r.useful,1);
 assert.equal((await techRound(env,"services",now,{fetcher,review})).status,"already_done");
 assert.deepEqual([...new Set(calls.filter(c=>c[0]!=="GET").map(c=>c[1]))],["api.keenable.ai"]);
 const s=await techSnapshot(DB);assert.equal(s.finds.length,1);assert.equal(s.finds[0].url,"https://fetchly.example.com/pricing");assert.equal(s.finds[0].verdict,"account");assert.equal(s.finds[0].use,"lettura di pagine");
 assert.equal(DB.sql.prepare("SELECT reason FROM tech_finds WHERE host='paid.example.org'").get().reason,"not_free");
 assert.equal(DB.sql.prepare("SELECT agent FROM agent_runs WHERE id LIKE 'tech-%'").get().agent,"Technology Scout");
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0].split("document.addEventListener('click'")[0];
 DB.sql.exec("INSERT INTO tech_models(id,found_at) VALUES('n/new:free',1)");
 const html=runInNewContext(script+"\nconst out=[];for(const t of tech){d={tech:t};out.push(techPanel())}out",{tech:[await techSnapshot(DB),{available:false},undefined],matchMedia:()=>({matches:false})});
 assert.match(html[0],/n\/new:free[\s\S]*In prova[\s\S]*Fetchly[\s\S]*Serve un conto/);assert.ok(!/undefined|NaN/.test(html.join("")));
 // A refused search is paused and not used up.
 const refuse=async()=>new Response("",{status:429,headers:{"Retry-After":"7200"}});
 assert.equal((await serviceRound(env,{fetcher:refuse,review,now:now+hour})).added,0);
 assert.equal((await techSnapshot(DB)).searches,1+VIDEO.length);assert.equal((await serviceRound(env,{fetcher:refuse,review,now:now+2*hour})).search,null);
});
test("the scout has its own minutes and works with every task, but not in a pause",async t=>{
 const all=[...PLACE_MINUTES,...SCOUT_MINUTES,LEARNING_MINUTE,REVIEW_MINUTE,CARE_MINUTE,MODEL_MINUTE,SERVICE_MINUTE];assert.equal(new Set(all).size,all.length);
 t.mock.method(globalThis,"fetch",async()=>Response.json({data:[entry("n/a:free")]}));
 const DB=database(),run=()=>worker.scheduled({cron:"* * * * *",scheduledTime:now},{DB}),n=()=>DB.sql.prepare("SELECT COUNT(*) n FROM agent_runs WHERE id LIKE 'tech-%'").get().n;
 const focus=f=>DB.sql.prepare("INSERT OR REPLACE INTO agent_focus(id,focus,updated_at) VALUES(1,?,'x')").run(f);
 DB.sql.exec("CREATE TABLE IF NOT EXISTS agent_focus(id INTEGER PRIMARY KEY,focus TEXT,updated_at TEXT)");
 focus("paused");await run();assert.equal(n(),0);focus("paid_work");await run();assert.equal(n(),1);
});
test("searches alternate between the studio and AION's own structure",()=>{
 assert.equal(new Set(SEARCHES).size,SEARCHES.length);assert.ok(SEARCHES.every(q=>typeof q==="string"&&!/undefined/.test(q)));
 assert.match(SEARCHES[0],/image/);assert.match(SEARCHES[1],/LLM/);
});
test("reasons learned by hand: research only, no commercial licence, not in Europe, a limit per address",()=>{
 const say=x=>assessService("Free tier, no card. ".repeat(12)+x)?.reason??null;
 for(const x of ["An API that is free for the research community.","For evaluation purposes only.","Only for your own internal, personal, non-commercial use.","Starter: everything in Free, plus Commercial License."])assert.equal(say(x),"private_use_only",x);
 for(const x of ["Free for research and commercial use.","Our research team is in Milan.","Everything in Free, plus priority support."])assert.equal(say(x),null,x);
 for(const x of ["The service is not available in the European Union.","The free plan is not available to users in the EEA.","Only available in the United States."])assert.equal(say(x),"region_excluded",x);
 for(const x of ["Available in the EU.","Some models are not available in the EU.","Data centers in Europe and the US."])assert.equal(say(x),null,x);
 const x={use:"data",free:"permanent",access:"none"};
 assert.deepEqual(judged(x,"Free 5000 requests / IP / day"),["rejected","ip_limited"]);assert.deepEqual(judged(x,"100 requests per IP."),["rejected","ip_limited"]);
 assert.deepEqual(judged(x,"5000 requests a day. Zip and script files."),["ready",null]);assert.deepEqual(judged({...x,access:"account"},"100 requests per IP."),["account",null]);
});
const model=(name,o={},task="Text Generation")=>({name,task:{name:task},created_at:o.created_at??"2026-10-09 01:37:45.295",properties:Object.entries(o).filter(([k])=>k!=="created_at").map(([property_id,value])=>({property_id,value}))});
test("the catalogue of the service in use shows its new free models and those about to be switched off",async()=>{
 const [a]=readCatalog([model("@cf/x/new"),model("https://bad"),{}],now);assert.deepEqual(a,{id:"@cf/x/new",task:"Text Generation",paid:0,retires:null,born:Date.parse("2026-10-09T01:37:45.295Z")});
 const DB=database(),base=[model("@cf/x/checker"),model("@cf/x/paid",{require_workers_paid:"true"}),model("@cf/x/old",{created_at:"2024-05-22 19:27:09.781"}),model("@cf/x/ending",{created_at:"2025-05-22 19:27:09.781",planned_deprecation_date:"2026-12-28"}),...Array.from({length:8},(_,i)=>model("@cf/y/m"+i,{created_at:"2024-01-01 00:00:00.000"}))];
 let list=base,asked=0;const env={DB,AI:{models:async({page})=>{if(page===1)asked++;return list.slice((page-1)*8,page*8)}}},fetcher=async()=>Response.json({data:[entry("n/a:free")]});
 const r=await modelRound(env,{fetcher,now});assert.equal(r.catalog.read,12);
 assert.deepEqual((await techSnapshot(DB)).catalog.map(m=>[m.id,m.retires]),[["@cf/x/checker",null],["@cf/x/ending","2026-12-28"]]);
 assert.equal(await catalogRound(env,now+hour),null);assert.equal(asked,1);
 list=[];assert.equal((await catalogRound(env,now+25*hour)).read,0);assert.equal((await techSnapshot(DB)).catalog.length,2,"a fault empties nothing");
 list=base.slice(1);await catalogRound(env,now+50*hour);assert.deepEqual((await techSnapshot(DB)).catalog.map(m=>m.id),["@cf/x/ending"]);
 assert.equal((await techSnapshot(DB)).searches,0);assert.equal(await catalogRound({DB},now),null);
});
test("open models are listed only with a licence that allows earning",async()=>{
 const open=(id,license,o={})=>({id,gated:false,likes:100,downloads:5,createdAt:"2026-05-25T14:19:58.000Z",tags:["license:"+license,...(o.tags??[])],...o,...(o.tags?{tags:["license:"+license,...o.tags]}:{})});
 const list=[open("a/effects","apache-2.0"),open("a/songs","mit"),open("a/private-use","cc-by-nc-4.0"),open("a/own-terms","other"),open("a/built-on-another","mit",{tags:["base_model:finetune:b/text"]}),open("a/unknown","mit",{likes:2}),open("a/closed","mit",{gated:"auto"}),open("a/unsaid","mit",{gated:undefined}),open("a/copy","mit",{tags:["base_model:quantized:b/x"]}),{id:"a/silent"},null];
 assert.deepEqual(readOpen(list).map(m=>m.id),["a/effects","a/songs","a/own-terms","a/built-on-another"]);assert.deepEqual(readOpen({}),[]);
 const DB=database(),asked=[];let answer=list;
 const fetcher=async url=>{if(url.includes("openrouter"))return Response.json({data:[]});assert.ok(new URL(url).searchParams.getAll("expand[]").includes("gated"));asked.push(new URL(url).searchParams.get("pipeline_tag"));return Response.json(answer)};
 const r=await modelRound({DB},{fetcher,now});assert.deepEqual(r.open,{task:OPEN_TASKS[0],read:4});
 assert.equal(await openRound({DB},now+hour,fetcher),null,"one task every four hours");
 answer=[];for(let i=1;i<=OPEN_TASKS.length;i++)await openRound({DB},now+i*4*hour,fetcher);
 assert.deepEqual(asked,[...OPEN_TASKS,OPEN_TASKS[0]]);assert.equal((await techSnapshot(DB)).open.length,4,"a fault empties nothing");
 answer=list.slice(1);DB.sql.exec("UPDATE tech_searches SET read_at=0 WHERE query='#open:text-to-audio'");await openRound({DB},now+40*hour,fetcher);
 assert.deepEqual((await techSnapshot(DB)).open.map(m=>m.id).sort(),["a/built-on-another","a/own-terms","a/songs"]);assert.equal((await techSnapshot(DB)).searches,0);
});

const facts=(x={})=>Object.fromEntries(Object.keys(CONDITIONS).map(k=>[k,x[k]??{answer:"yes",quote:"Free plan: 20 clips every day"}]));
test("moving scenes come first: own searches, two pages out of three, conditions proved by the page",async()=>{
 const DB=database(),env={DB},asked=[];
 const home="<p>"+"Animate any picture with our API. Free plan: 20 clips every day, forever. ".repeat(5)+"</p>",price="<p>"+"Free plan without watermark, commercial use included, no credit card. ".repeat(5)+"</p>";
 const fetcher=async(url,o)=>{
  if(url.includes("keenable")){asked.push(JSON.parse(o.body).query);return Response.json({results:[{url:"https://clips.example.com/",title:"Clips"},{url:"https://half.example.org/",title:"Half"},{url:"https://app.klingai.com/global",title:"Kling"},{url:"https://modal.com/pricing",title:"Modal"}]})}
  return new Response(url.endsWith("/pricing")?price:home);
 };
 const review=async(env,agent,brief)=>{
  const half=brief.messages[1].content.includes("half.example.org");assert.match(brief.messages[1].content,/without watermark/);
  return {provider:"sealion",...brief.parse(JSON.stringify({free:"permanent",access:"account",use:"video",quote:"Free plan: 20 clips every day",conditions:facts({clean:{answer:"yes",quote:"Free plan without watermark"},...(half?{commercial:{answer:"yes",quote:"a sentence that is not there"}}:{})})}))};
 };
 const r=await serviceRound(env,{fetcher,review,now});
 assert.equal(r.search,"video:"+VIDEO[0]);assert.deepEqual(asked,[VIDEO[0]]);assert.equal(r.added,2,"those ruled out by hand never come back");assert.equal(r.useful,2);
 const s=await techSnapshot(DB);assert.deepEqual(s.video.map(v=>[v.host,v.missing]),[["clips.example.com",[]],["half.example.org",["commercial"]]]);
 assert.ok(s.ruled.length===RULED_OUT.length&&s.ruled.every(x=>x.host&&x.reason));
 // The next search of the priority waits three hours: the others have their turn in between.
 assert.ok((await serviceRound(env,{fetcher,review,now:now+hour})).list);
 assert.equal((await serviceRound(env,{fetcher,review,now:now+3*hour})).search,"video:"+VIDEO[1]);
 // Two of the three pages are for the priority, and the general queue still moves.
 DB.sql.exec("DELETE FROM tech_finds");quiet(DB,now+4*hour);
 const add=DB.sql.prepare("INSERT INTO tech_finds(host,url,title,origin,found_at) VALUES(?,?,?,?,?)");
 for(let i=0;i<4;i++){add.run("v"+i+".dev","https://v"+i+".dev/","V","video:x",9);add.run("g"+i+".dev","https://g"+i+".dev/","G","free x",1)}
 for(const [name] of LISTS)DB.sql.prepare("INSERT OR REPLACE INTO tech_searches(query,read_at) VALUES(?,?)").run("github:"+name,now+4*hour);
 await serviceRound(env,{fetcher,review:async()=>null,now:now+4*hour});
 assert.deepEqual(DB.sql.prepare("SELECT substr(host,1,1) k,COUNT(*) n FROM tech_finds WHERE attempts=1 AND host LIKE '__.dev' GROUP BY 1 ORDER BY 1").all().map(x=>[x.k,x.n]),[["g",1],["v",2]]);
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").split("<script>")[1].split("</script>")[0].split("document.addEventListener('click'")[0];
 const [full,none,old]=runInNewContext(script+"\nconst out=[];for(const t of tech){d={tech:t};out.push(filmPanel()+filmReady().length)}out",{tech:[s,{...s,video:[]},{available:false}],matchMedia:()=>({matches:false})});
 assert.match(full,/1 da valutare[\s\S]*Clips[\s\S]*Da approfondire[\s\S]*Half[\s\S]*uso commerciale[\s\S]*klingai\.com/);assert.match(none,/Nessun candidato/);assert.equal(old,"0");assert.ok(!/undefined|NaN/.test(full+none));
});
test("one broken condition is enough to refuse a video service, but only with its sentence",()=>{
 const x={free:"permanent",access:"account",use:"video",facts:facts()},no={answer:"no",quote:"x"};
 assert.deepEqual(judgedVideo(x),["account",null]);
 for(const [k,reason] of [["renews","not_renewed"],["commercial","private_use_only"],["clean","watermark"],["callable","needs_person"],["animates","not_animating"]])assert.deepEqual(judgedVideo({...x,facts:facts({[k]:no})}),["rejected",reason]);
 assert.deepEqual(judgedVideo({...x,use:"compute",facts:facts({clean:no})}),["account",null],"a GPU puts no watermark");
 const b=videoBrief({host:"a.dev",title:"A"},"The free plan gives 10 clips every month. Videos carry a watermark."),say=q=>b.parse(JSON.stringify({free:"permanent",access:"none",use:"video",quote:"free plan gives 10 clips",conditions:{clean:{answer:"no",quote:q}}})).facts;
 assert.equal(say("Videos carry a watermark").clean.answer,"no");assert.equal(say("Invented sentence").clean.answer,"unknown");assert.equal(say("Videos carry a watermark").renews.answer,"unknown");
});

test("services already known get the conditions of the priority, and those ruled out leave the list",async()=>{
 const DB=database(),env={DB},add=DB.sql.prepare("INSERT INTO tech_finds(host,url,title,origin,found_at,verdict,use,next_check_at) VALUES(?,?,?,'free x',1,?,?,?)"),far=now+90*day;
 await serviceRound(env,{fetcher:async()=>new Response("",{status:503}),review:async()=>null,now:now-9*day});
 add.run("app.modal.com","https://app.modal.com/","Modal","account","compute",far);add.run("known.dev","https://known.dev/","Known","account","ai_engine",far);add.run("bad.dev","https://bad.dev/","Bad","rejected",null,far);
 const text="<p>"+"Free plan: 20 clips every day, forever, from our API. ".repeat(9)+"</p>";
 const fetcher=async url=>url.includes("keenable")?Response.json({results:["known.dev","bad.dev"].map(h=>({url:"https://"+h+"/",title:h}))}):new Response(text);
 const review=async(env,agent,brief)=>({provider:"sealion",...brief.parse(JSON.stringify({free:"permanent",access:"account",use:"video",quote:"Free plan: 20 clips every day",conditions:facts()}))});
 await serviceRound(env,{fetcher,review,now});
 const get=h=>DB.sql.prepare("SELECT verdict,reason,origin,next_check_at at FROM tech_finds WHERE host=?").get(h);
 assert.equal(get("app.modal.com"),undefined);assert.equal(get("bad.dev").origin,"free x");assert.match(get("known.dev").origin,/^video:/);
 assert.deepEqual((await techSnapshot(DB)).video.map(v=>v.host),["known.dev"]);
 // Found by a general search: recognised as a video service at the first reading, with its conditions at the next.
 quiet(DB,now+2*hour);DB.sql.exec("DELETE FROM tech_finds");add.run("late.dev","https://late.dev/","Late","new",null,0);
 await serviceRound(env,{fetcher,review,now:now+hour});assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM tech_video WHERE host='late.dev'").get().n,0);
 await serviceRound(env,{fetcher,review,now:now+2*hour});assert.equal(DB.sql.prepare("SELECT COUNT(*) n FROM tech_video WHERE host='late.dev'").get().n,1);
});

test("a free allowance that opens only after a payment is refused",()=>{
 const say=x=>assessService("Free tier every month, no card. ".repeat(9)+x)?.reason??null;
 for(const x of ["You must first top up your wallet (minimum US$10) to unlock the Free Tier.","The free tier is active after your first payment."])assert.equal(say(x),"payment_first",x);
 for(const x of ["Top up your wallet when the free tier is not enough.","Use the free plan, then add credits to go faster.","No deposit is required to access the free tier.","The free plan requires no deposit.","The free tier does not require a deposit.","The free plan requires no first payment."])assert.equal(say(x),null,x);
});
