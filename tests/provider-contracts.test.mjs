import test from "node:test";
import assert from "node:assert/strict";
import {pickHordeModel,hordeProvider} from "../manager/horde-provider.mjs";
import {found} from "../src/pool-finder.mjs";
import {readFileSync} from "node:fs";
import {DatabaseSync} from "node:sqlite";
import {contracts,syncContracts,callsLeft,productionBlock} from "../manager/provider-contracts.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
test("AION stays within every published limit and the document shows the same numbers",()=>{
 const doc=readFileSync(new URL("../docs/contratti-motori.md",import.meta.url),"utf8").replace(/(?<=\d)\.(?=\d{3})/g,"");
 for(const [name,{official:o,aion:a}] of Object.entries(contracts)){
  for(const k of ["minute","day","tokensDay","neuronsDay"])if(o[k])assert.ok(a[k]<=o[k],name+" "+k);
  if(!o.day&&!o.neuronsDay&&!["freeagent","talos","gonka","aether","zai","inferaft","freeai","modelscope","tavily","firecrawl","jina","lyrenth","freeaicom","dlnew","browserbase_search","browserbase_fetch"].includes(name))assert.equal(a.day,null,name+" has no published daily limit");
  if(o.tokensMonth)assert.ok(a.tokensDay*31<=o.tokensMonth,name+" monthly pilot budget");
  if(o.hour)assert.ok(a.minute*60<=o.hour,name);
  if(o.creditsMonth)assert.ok(a.day*31<=o.creditsMonth,name+" monthly credit pilot");
  if(o.requestsMonth)assert.ok(a.day*31<=o.requestsMonth,name+" monthly request pilot");
  const row=doc.split("\n").find(l=>l.startsWith("| "+name));
  assert.ok(row?.includes(a.minute+" al minuto, "+(a.day??"senza tetto")+" al giorno"),name);
  for(const k of ["tokensDay","neuronsDay"])if(a[k])assert.ok(row.includes(String(a[k])),name+" "+k);
 }
});
test("contracts replace hand-written limits without enabling anything, and tokens stop an engine",async()=>{
 const sql=new DatabaseSync(":memory:"),DB={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>({meta:s.run(...p)}),first:()=>s.get(...p),all:()=>({results:s.all(...p)})}},batch:l=>l.map(x=>x.run())};
 await ensureInfrastructure(DB);
 sql.exec("INSERT INTO ai_provider_limits VALUES('sealion',100,5,1,'by hand','x')");
 await syncContracts(DB);await syncContracts(DB);
 const row=sql.prepare("SELECT daily_limit d,minute_limit m FROM ai_provider_limits WHERE provider='sealion'").get();
 assert.equal(row.d,9*1440);assert.equal(row.m,9);
 assert.equal(sql.prepare("SELECT COUNT(*) n FROM ai_infrastructure WHERE enabled=1 AND infrastructure_type<>'service'").get().n,0);
 sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('sealion','cloudflare')");
 const env={DB,AION_D1_ROUTING:"yes"},now=Date.now(),day=new Date(now).toISOString().slice(0,10);
 for(let i=0;i<9;i++)assert.equal(await reserveProvider(env,"sealion",now),true);
 assert.equal(await reserveProvider(env,"sealion",now),false);
 assert.equal(await reserveProvider(env,"cloudflare",now),true);
 sql.prepare("INSERT INTO ai_daily_usage VALUES('cloudflare',?,1,0,100,7990,1)").run(day);
 assert.equal(await reserveProvider(env,"cloudflare",now),false);
 assert.equal(callsLeft({provider:"cloudflare",used:0}),700);
 assert.equal(callsLeft({provider:"groq",used:12,tokens:20000,measured:10}),78);
 assert.equal(callsLeft({provider:"requesty",used:5}),Infinity);
});
test("work that never stops goes to engines without a daily limit, in parallel on different ones",async()=>{
 const {routeAgentReview}=await import("../src/agent-review-router.mjs");
 const {ideasSchema,takeIdeas,proposeSearches}=await import("../src/search-ideas.mjs");
 const {ensureAccounting}=await import("../manager/accounting.mjs");
 const sql=new DatabaseSync(":memory:"),DB={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>({meta:s.run(...p)}),first:()=>s.get(...p),all:()=>({results:s.all(...p)})}},batch:l=>l.map(x=>x.run())};
 const {syncIntegrationKnowledge}=await import("../manager/integration-knowledge.mjs");
 await ensureInfrastructure(DB);await ensureAccounting(DB);await syncIntegrationKnowledge(DB);await syncContracts(DB);
 sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider IN ('groq','sealion','kilo')");
 const env={DB,AION_D1_ROUTING:"yes",AION_GROQ_FREE_VERIFIED:"true",GROQ_API_KEY:"k",AION_SEALION_FREE_VERIFIED:"true",SEALION_API_KEY:"k",AION_SEALION_MODEL:"m",AION_KILO_FREE_VERIFIED:"true",AION_KILO_MODEL:"m:free"};
 const review=(e,a,b,o)=>routeAgentReview(e,a,b,{...o,fetcher:async()=>Response.json({choices:[{message:{content:'{"queries":["mainnet faucet drip","ETH free draw","testnet faucet","<b>bad</b>"]}'},finish_reason:"stop"}],usage:{total_tokens:10}})});
 await ideasSchema(DB);
 const now=Date.now(),first=await proposeSearches(env,"Crypto Work",now,{review});
 assert.equal(first.status,"advice");assert.deepEqual(first.queries,["mainnet faucet drip","eth free draw"]);
 assert.deepEqual((await takeIdeas(DB,3,now)).sort(),["eth free draw","mainnet faucet drip"]);assert.deepEqual(await takeIdeas(DB,3,now),[]);
 const used=()=>sql.prepare("SELECT provider FROM provider_quota ORDER BY provider").all().map(r=>r.provider);
 assert.ok(!used().includes("groq"));
 const brief={items:[{}],messages:[{content:"a"},{content:"b"}],parse:()=>({status:"advice"})};
 const both=await Promise.all([0,1].map(turn=>review(env,"x",brief,{steady:true,turn,remember:false})));
 assert.deepEqual(both.map(r=>r.provider).sort(),["kilo","sealion"]);
 // An engine that mostly fails today takes no turns, but it stays as a reserve.
 sql.exec("INSERT INTO ai_daily_usage(provider,day,ok,failed,measured) VALUES('kilo',date('now'),1,9,0) ON CONFLICT(provider,day) DO UPDATE SET ok=1,failed=9");
 for(const turn of [0,1,2])assert.equal((await review(env,"x",brief,{steady:true,turn,remember:false})).provider,"sealion");
 sql.exec("UPDATE ai_infrastructure SET enabled=0 WHERE provider='sealion'");
 assert.equal((await review(env,"x",brief,{steady:true,turn:0,remember:false})).provider,"kilo");
 sql.exec("UPDATE ai_infrastructure SET enabled=1 WHERE provider='sealion'");
 // The same searches are not proposed twice.
 assert.equal((await proposeSearches(env,"Crypto Work",now,{review})).status,"unavailable");
});
test("AI Horde skips role-play and tiny models, and web results get the usual filters",async()=>{
 assert.equal(pickHordeModel(["koboldcpp/Qwen3-0.6B","koboldcpp/Qwen3.5-35B-A3B-heretic-v2","koboldcpp/gemma-4-E4B-it","Qwen/Qwen4-35B-A3B"]),"Qwen/Qwen4-35B-A3B");
 assert.equal(pickHordeModel(["koboldcpp/Qwen3-0.6B","koboldcpp/L3-8B-Stheno-v3.2"]),null);
 const p=hordeProvider({fetchImpl:async(u,o)=>u.endsWith("/models")?Response.json({data:[{id:"koboldcpp/Apertus-v1.5-8B"}]}):(assert.equal(o.headers.Authorization,"Bearer 0000000000"),Response.json({choices:[{message:{content:"<think>hm</think> {}"}}]}))});
 assert.equal(await p.complete({role:"r",input:"i"}),"{}");
 const rows=found("web",JSON.stringify({results:[{title:"Free ETH faucet on mainnet",url:"https://drip.example.org/claim?ref=1"},{title:"Sepolia faucet",url:"https://a.example.org/"},{title:"Weather",url:"https://b.example.org/"},{title:"Faucet list",url:"https://github.com/x/y"}]}),"https://api.keenable.ai/");
 assert.deepEqual(rows,[{url:"https://drip.example.org/claim",title:"Free ETH faucet on mainnet"}]);
});

test("providers without a verified recurring production plan are blocked even with old approvals",async()=>{
 for(const name of ["cerebras","sambanova","huggingface","together","deepinfra","fireworks","mistral"]){assert.ok(productionBlock(name));assert.equal(await reserveProvider({DB:{prepare(){throw Error("must stop before storage")}},AION_D1_ROUTING:"yes"},name),false)}
});
