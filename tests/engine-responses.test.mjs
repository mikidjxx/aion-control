import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync,readdirSync} from "node:fs";
import {edgeProvider} from "../manager/edge-provider.mjs";
import {cloudProvider} from "../manager/cloud-providers.mjs";
import {buildBrief,parseReview} from "../src/adviser.mjs";
const args={role:"test",input:"19 + 23",maxTokens:1500};
const edge=(model,run)=>edgeProvider({ai:{run},model,hardZeroSpend:true,maxRequests:1});
const chat=content=>({choices:[{message:{content}}],usage:{total_tokens:9}});
test("Workers AI answers are read in both the legacy and the chat completions format",async()=>{
 for(const reply of [{response:"42"},chat("42"),chat([{type:"text",text:"42"}])]){
  let usage;
  assert.equal(await edge("@cf/test",async()=>reply).complete({...args,measure:u=>usage=u}),"42");
  assert.deepEqual(usage,reply.usage);
 }
});
test("reasoning is limited per model so the answer fits in max_tokens",async()=>{
 const sent={};
 for(const model of ["@cf/google/gemma-4-26b-a4b-it","@cf/openai/gpt-oss-20b","@cf/test"])
  await edge(model,async(m,body)=>{sent[m]=body;return chat("ok")}).complete(args);
 assert.deepEqual(sent["@cf/google/gemma-4-26b-a4b-it"].chat_template_kwargs,{enable_thinking:false});
 assert.equal(sent["@cf/openai/gpt-oss-20b"].reasoning_effort,"low");
 assert.equal("reasoning_effort" in sent["@cf/test"],false);
 assert.equal(sent["@cf/test"].max_tokens,1500);
});
test("an answer consumed by reasoning is reported as empty_response and its tokens are still counted",async()=>{
 await assert.rejects(edge("@cf/test",async()=>chat(null)).complete(args),/^Error: empty_response$/);
 let body,usage;
 const p=cloudProvider({vendor:"openrouter",model:"openrouter/free",key:"fake",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
  fetchImpl:async(url,o)=>{body=JSON.parse(o.body);return Response.json(chat(null))}});
 await assert.rejects(p.complete({...args,measure:u=>usage=u}),/^Error: empty_response$/);
 assert.equal(usage.total_tokens,9);
 assert.deepEqual(body.reasoning,{effort:"low",exclude:true});
 assert.deepEqual(body.provider.max_price,{prompt:0,completion:0});
});
const long="Reward 12 USDC for approved\n data. "+"Detail ".repeat(40);
const brief=buildBrief("Crypto Work",{candidates:[{source:"githubissues",title:"Task",amountMention:true,explicitPermission:false,evidenceExcerpt:long}]});
test("a list of reviews keeps the first entry that passes, invented quotes still fail",()=>{
 const good={ref:"C1",quote:"Reward 12 USDC for approved data.",step:"check_scope"},bad={...good,quote:"Reward 900 USDC guaranteed"};
 assert.equal(parseReview(JSON.stringify([bad,good]),brief).quote,good.quote);
 assert.throws(()=>parseReview(JSON.stringify([bad]),brief),/unsupported_evidence/);
 assert.throws(()=>parseReview(JSON.stringify([]),brief),/unsupported_evidence/);
 assert.throws(()=>parseReview("null",brief),/unsupported_evidence/);
});
test("an over-long literal quote is cut, not rejected",()=>{
 const r=parseReview(JSON.stringify({ref:"C1",quote:long.slice(0,220),step:"check_scope"}),brief);
 assert.equal(r.quote.length,160);assert.equal(r.step,"verify_permission");assert.equal(r.authorizedAction,false);
});
test("migrations apply twice and the busiest query uses an index",()=>{
 const sql=new DatabaseSync(":memory:"),dir=new URL("../migrations/",import.meta.url);
 for(let i=0;i<2;i++)for(const f of readdirSync(dir).sort())sql.exec(readFileSync(new URL(f,dir),"utf8"));
 const plan=sql.prepare("EXPLAIN QUERY PLAN SELECT summary FROM agent_runs WHERE agent='x' ORDER BY started_at DESC LIMIT 1").all();
 assert.match(plan[0].detail,/USING INDEX agent_runs_agent_started/);
});
const reply=[],send=(vendor,model,key)=>cloudProvider({vendor,model,key,freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,
 fetchImpl:async(url,o)=>{reply[0]={url,headers:o.headers,body:JSON.parse(o.body)};return Response.json(chat("ok"))}});
test("OpenRouter uses its own free router by default and optional pinned free models only",async()=>{
 assert.equal(await send("openrouter","openrouter/free","fake").complete(args),"ok");
 const {body}=reply[0];
 assert.equal(body.model,"openrouter/free");
 assert.ok(!body.models);
 let selected;
 const p=cloudProvider({vendor:"openrouter",model:"openrouter/free",key:"fake",freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,freeModels:["a:free","b:free","c:free","d:free"],fetchImpl:async(u,o)=>{selected=JSON.parse(o.body);return Response.json(chat("ok"))}});
 assert.equal(await p.complete(args),"ok");assert.deepEqual(selected.models,["a:free","b:free","c:free"]);assert.equal(selected.provider.max_price.completion,0);
 assert.deepEqual(body.provider,{max_price:{prompt:0,completion:0}});
});
test("OVHcloud works without a key and sends none; other vendors still need one",async()=>{
 assert.equal(await send("ovhcloud","m").complete(args),"ok");
 assert.equal("Authorization" in reply[0].headers,false);
 for(const v of ["zai","groq"])assert.equal(send(v,"m").enabled,false);
 assert.equal(await send("zai","glm-4.7-flash","fake").complete(args),"ok");
 assert.deepEqual(reply[0].body.thinking,{type:"disabled"});
});
test("Nemotron answers without reasoning first, other free models keep it short",async()=>{
 await send("kilo","nvidia/nemotron-3.5-super-vl:free").complete(args);assert.deepEqual(reply[0].body.reasoning,{enabled:false});
 await send("kilo","liquid/lfm-3-1.7b:free").complete(args);assert.deepEqual(reply[0].body.reasoning,{effort:"low",exclude:true});
});
