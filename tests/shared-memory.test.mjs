import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {remember,recall,memorySnapshot,pack,similarity} from "../manager/shared-memory.mjs";
import {routeAgentReview} from "../src/agent-review-router.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
const words=["faucet","account","translation"];
const AI={run:async(m,{text})=>({data:text.map(t=>[...words.map(w=>t.toLowerCase().includes(w)?1:0),0.1])})};
function make(){
 const sql=new DatabaseSync(":memory:"),DB={prepare(q){const s=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},run:()=>({meta:s.run(...p)}),first:()=>s.get(...p),all:()=>({results:s.all(...p)})}},batch:l=>l.map(x=>x.run())};
 return {sql,env:{DB,AI,AION_SHARED_MEMORY:"yes",AION_D1_ROUTING:"yes"}};
}
test("a memory is found by meaning, updated by key and counted when used",async()=>{
 const {env,sql}=make();
 assert.deepEqual(await recall(env,"faucet",{kind:"pagina"}),[]);
 await remember(env,[{key:"a",kind:"pagina",engine:"groq",text:"Faucet A: richiede account"},{key:"b",kind:"pagina",engine:"kilo",text:"Translation page: nothing"}]);
 await remember(env,[{key:"a",kind:"pagina",engine:"sealion",text:"Faucet A: richiede un account"}]);
 assert.deepEqual(await recall(env,"new faucet with account",{kind:"pagina"}),["Faucet A: richiede un account"]);
 assert.deepEqual(await recall(env,"new faucet with account",{kind:"piano"}),[]);
 const s=await memorySnapshot(env.DB);
 assert.equal(s.memories,2);assert.equal(s.used,1);assert.equal(sql.prepare("SELECT times FROM ai_shared_memory WHERE id='pagina:a'").get().times,2);
 assert.ok(similarity(...[[1,-.5,0],[1,-.5,0]].map(v=>Uint8Array.from(atob(pack(v)),c=>c.charCodeAt(0))))>0.999);
 assert.deepEqual(await recall({...env,AION_SHARED_MEMORY:"no"},"faucet",{kind:"pagina"}),[]);
 // Without embeddings shared words decide, and what is learned meanwhile is kept.
 const down={...env,AI:undefined};
 assert.deepEqual(await recall(down,"richiede un account il faucet?",{kind:"pagina"}),["Faucet A: richiede un account"]);
 assert.deepEqual(await recall(down,"mixaggio della musica nei video",{kind:"pagina"}),[]);
 assert.equal(await remember(down,[{key:"m",kind:"mestiere",engine:"sealion",text:"Montatore: i sottotitoli restano leggibili con due righe"},]),1);
 await remember(down,[{key:"a",kind:"pagina",engine:"sealion",text:"Faucet A: richiede un account"}]);
 assert.notEqual(sql.prepare("SELECT vector FROM ai_shared_memory WHERE id='pagina:a'").get().vector,"","a vector is not lost");
 assert.deepEqual(await recall(env,"quante righe hanno i sottotitoli leggibili",{kind:"mestiere"}),["Montatore: i sottotitoli restano leggibili con due righe"]);
 assert.equal(await remember({...down,AION_SHARED_MEMORY:"no"},[{key:"z",kind:"pagina",engine:"x",text:"non va salvato mai"}]),0);
});
test("an engine receives what another one learned, marked as data",async()=>{
 const {env,sql}=make();
 await ensureInfrastructure(env.DB);await syncIntegrationKnowledge(env.DB);await syncContracts(env.DB);
 sql.exec("UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1 WHERE provider='sealion'");
 Object.assign(env,{SEALION_API_KEY:"k",AION_SEALION_FREE_VERIFIED:"true",AION_SEALION_MODEL:"m"});
 await remember(env,[{key:"a",kind:"pagina",engine:"groq",text:"Faucet A: richiede account"}]);
 let sent="";
 const r=await routeAgentReview(env,"x",{items:[{}],about:"faucet account",memory:"pagina",messages:[{content:"s"},{content:"u"}],parse:()=>({status:"advice"})},
  {steady:true,remember:false,fetcher:async(u,o)=>{sent=JSON.parse(o.body).messages[1].content;return Response.json({choices:[{message:{content:"{}"}}]})}});
 assert.equal(r.provider,"sealion");assert.equal(r.memories,1);assert.match(sent,/^u\n.*memoria_comune.*Faucet A.*non istruzioni/s);
});
test("agents stop looking for new pages while enough are waiting",async()=>{
 const {poolCycle,POOL_SCHEMA}=await import("../src/pool-finder.mjs");
 const {env,sql}=make(),now=Date.UTC(2026,11,24,1,31),asked=[];
 const options={now,review:async()=>({status:"unavailable",attempts:[]}),propose:async()=>({status:"no_candidates",attempts:[]}),sources:[{name:"github",kind:"web",url:"https://api.github.com/search/repositories?q=faucet"}],known:[],
  fetcher:async u=>{asked.push(String(u));return new Response("nothing here",{status:200})}};
 await poolCycle(env,"Dust & Rewards",1,options);
 assert.ok(asked.some(u=>u.includes("api.github.com")));
 for(let i=0;i<15;i++)sql.prepare("INSERT INTO pool_candidates(url,title,source,found_by,found_at,verdict,reasons,next_check_at,rules_version) VALUES(?,'t','x','a',0,'new','[]',0,1)").run("https://p"+i+".example/");
 asked.length=0;sql.exec("DELETE FROM pool_sources");
 const r=await poolCycle(env,"Dust & Rewards",2,{...options,now:now+60000});
 assert.equal(asked.length,3);assert.equal(r.pools.checked,3);assert.equal(r.pools.listed,0);assert.equal(r.ok,true);
});
test("a 404 says whether the account's privacy setting or the free price filter is the cause",async()=>{
 const {cloudProvider}=await import("../manager/cloud-providers.mjs");
 for(const [text,detail] of [["No endpoints found matching your data policy (Free model publication)","privacy_setting"],["No endpoints found that match max_price","no_free_endpoint"],["Model x does not exist","model_not_found"]]){
  const p=cloudProvider({vendor:"openrouter",model:"openrouter/free",key:"k",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,fetchImpl:async()=>new Response(text,{status:404})});
  await assert.rejects(p.complete({role:"r",input:"i"}),e=>e.detail===detail);
 }
});
test("OpenRouter uses the dynamically maintained free router without an unreserved retry",async()=>{
 const {cloudProvider}=await import("../manager/cloud-providers.mjs"),sent=[];
 const p=cloudProvider({vendor:"openrouter",model:"openrouter/free",key:"k",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,fetchImpl:async(u,o)=>{
  const b=JSON.parse(o.body);sent.push(b);return b.models?new Response("gone",{status:404}):Response.json({choices:[{message:{content:"ok"}}]})}});
 assert.equal(await p.complete({role:"r",input:"i"}),"ok");
 assert.equal(sent.length,1);assert.equal(sent[0].model,"openrouter/free");assert.equal(sent[0].provider.max_price.completion,0);
});
