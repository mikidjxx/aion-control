import test from "node:test";
import assert from "node:assert/strict";
import {researchKey,researchCredentialState,tavilySearch,firecrawlPage,jinaReaderPage,lyrenthPage,lyrenthTarget,researchDiagnosticProviders,pollinationsDiagnostic,researchServices} from "../manager/research-services.mjs";
import {configuredScoutProviders,scoutProviders} from "../manager/scout-providers.mjs";
import {ensureInfrastructure,activateAttestedScouts} from "../manager/infrastructure-registry.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {account} from "../manager/accounting.mjs";
import {database} from "./helpers/d1.mjs";
const env={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",
 AION_TAVILY_KEY:"fake-tavily",AION_TAVILY_ZERO_SPEND:"confirmed",
 AION_FIRECRAWL_KEY:"fake-firecrawl",AION_FIRECRAWL_ZERO_SPEND:"confirmed",
 AION_POLLINATIONS_KEY:"fake-pollinations",AION_POLLINATIONS_ZERO_SPEND:"confirmed",
 AION_MODELSCOPE_KEY:"fake-modelscope",AION_MODELSCOPE_ZERO_SPEND:"confirmed",
 AION_FREEAI_KEY:"fake-freeai",AION_FREEAI_ZERO_SPEND:"confirmed"};
test("research keys need account attestation and a working quota/routing guard",()=>{
 assert.equal(researchKey(env,"tavily"),"fake-tavily");
 for(const bad of [{AION_PAUSED:"true"},{AION_D1_ROUTING:"no"},{AION_GLOBAL_QUOTA_REVIEWED:"no"},{AION_TAVILY_ZERO_SPEND:"no"}])assert.equal(researchKey({...env,...bad},"tavily"),null);
});
test("Tavily only sends basic public queries and bounded results",async()=>{
 const rows=await tavilySearch(env,"public encyclopedia",async(url,init)=>{
  assert.equal(url,"https://api.tavily.com/search");assert.equal(init.redirect,"error");
  assert.equal(init.headers.Authorization,"Bearer fake-tavily");
  const b=JSON.parse(init.body);assert.equal(b.search_depth,"basic");assert.equal(b.auto_parameters,false);assert.equal(b.max_results,3);assert.equal(b.include_raw_content,false);
  return Response.json({results:[{url:"https://example.com",title:"Example"}]})
 });
 assert.deepEqual(rows,[{url:"https://example.com",title:"Example"}]);
 await assert.rejects(tavilySearch(env,"https://private.com",()=>assert.fail("invalid query must not call")));
});
test("Firecrawl uses one basic markdown page, never enhanced proxy or extraction",async()=>{
 const body=await firecrawlPage(env,"https://example.com/",async(url,init)=>{
  assert.equal(url,"https://api.firecrawl.dev/v2/scrape");assert.equal(init.redirect,"error");
  assert.deepEqual(JSON.parse(init.body),{url:"https://example.com/",formats:["markdown"],onlyMainContent:true,proxy:"basic"});
  return Response.json({success:true,data:{markdown:"A test page"}});
 });
 assert.equal(body,"A test page");
 for(const invalid of ["http://example.com/","https://127.0.0.1/","https://localhost/","https://user:pass@example.com/"])await assert.rejects(firecrawlPage(env,invalid,()=>assert.fail("unsafe link")));
});
test("Pollinations never calls an absent, paid or safety-surcharged model",async()=>{
 const good={name:researchServices.pollinations.model,paid_only:false,required_safety:[],pricing:{currency:"pollen"},supported_endpoints:["/v1/chat/completions"]};
 for(const entry of [null,{...good,paid_only:true},{...good,pricing:{input:1}},{...good,required_safety:["shield"]}]){
  let calls=0;await assert.rejects(pollinationsDiagnostic(env,async(url)=>{calls++;assert.ok(url.endsWith("?free=true"));return Response.json(entry?[entry]:[])}));assert.equal(calls,1);
 }
 let calls=0;const answer=await pollinationsDiagnostic(env,async(url,init)=>{
  calls++;if(calls===1){assert.equal(init.headers,undefined);return Response.json([good])}
  assert.equal(url,"https://gen.pollinations.ai/v1/chat/completions");assert.equal(JSON.parse(init.body).model,good.name);return Response.json({choices:[{message:{content:'{"answer":42}'}}]})
 });
 assert.equal(answer,'{"answer":42}');assert.equal(calls,2);
});
test("Free.ai and ModelScope have fixed models, low daily limits and no paid fallback",async()=>{
 for(const provider of configuredScoutProviders(env,async(url,init)=>{
  const body=JSON.parse(init.body);assert.equal(body.stream,false);assert.ok(["qwen7b","Qwen/Qwen4-35B-A3B"].includes(body.model));return Response.json({choices:[{message:{content:"ok"}}]})
 })){
  assert.ok(["freeai","modelscope"].includes(provider.id.split(":")[0]));assert.equal(await provider.complete({role:"review",input:"public test"}),"ok");
 }
 assert.equal(scoutProviders.freeai.day,20);assert.equal(scoutProviders.modelscope.day,2);
});
test("research service reservations require a successful diagnostic and honor billing stops",async()=>{
 const db=database(),e={...env,DB:db},now=Date.now();
 await ensureInfrastructure(db);await activateAttestedScouts(e);
 assert.equal(await reserveProvider(e,"tavily",now),false);
 assert.equal(await reserveProvider(e,"tavily",now,{diagnostic:true}),true);
 db.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run("tavily",new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),researchServices.tavily.model);
 assert.equal(await reserveProvider(e,"tavily",now),false);
 assert.equal(await reserveProvider(e,"tavily",now+60000),true);
 await assert.rejects(account(e,"tavily",()=>{throw Error("Provider unavailable: 402")}));
 assert.equal(await reserveProvider(e,"tavily",now+120000),false);
});

test("Jina Reader anonymous calls never send a secret, query string or authorization",async()=>{
 const e={...env,AION_JINA_ZERO_SPEND:"confirmed",JINA_API_KEY:"must-not-send"};
 assert.equal(researchKey(e,"jina"),"anonymous");
 assert.equal(researchKey({...e,AION_JINA_ZERO_SPEND:"no"},"jina"),null);
 const body=await jinaReaderPage(e,"https://example.com/?token=private#frag",async(url,init)=>{
  assert.equal(url,"https://r.jina.ai/https://example.com/");
  assert.equal(init.redirect,"error");assert.equal(init.method,"GET");assert.equal(init.headers.Authorization,undefined);
  return new Response("Title: Example Domain\nMarkdown Content:\nExample Domain is a public documentation domain.",{headers:{"Content-Type":"text/plain"}});
 });
 assert.equal(body,"Example Domain is a public documentation domain.");
 for(const status of [401,402,429])await assert.rejects(jinaReaderPage(e,"https://example.com/",async()=>new Response("",{status})),new RegExp(String(status)));
 await assert.rejects(jinaReaderPage(e,"https://localhost/",()=>assert.fail("private site")));
 await assert.rejects(jinaReaderPage(e,"https://example.com/",async()=>Response.json({error:"not a page"})));
 const diagnostic=researchDiagnosticProviders(e,async()=>new Response("Example Domain is a public documentation domain.")).find(p=>p.id.startsWith("jina:"));
 assert.equal(await diagnostic.complete({}),'{"answer":42}');
});
test("Jina enrollment is diagnostic-first, rate limited and never revives a disabled row",async()=>{
 const DB=database(),e={...env,DB,AION_JINA_ZERO_SPEND:"confirmed"},now=Date.now();
 await ensureInfrastructure(DB);await activateAttestedScouts(e);
 assert.equal(DB.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='jina'").get().status,"diagnostic_pending");
 assert.equal(await reserveProvider(e,"jina",now),false);
 assert.equal(await reserveProvider(e,"jina",now,{diagnostic:true}),true);
 DB.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run("jina",new Date(now).toISOString().slice(0,10),new Date(now).toISOString(),researchServices.jina.model);
 assert.equal(await reserveProvider(e,"jina",now),false);
 DB.sql.prepare("UPDATE ai_infrastructure SET status='diagnostic_verified' WHERE provider='jina'").run();
 assert.equal(await reserveProvider(e,"jina",now+60000),true);
 DB.sql.prepare("UPDATE ai_infrastructure SET enabled=0 WHERE provider='jina'").run();
 await activateAttestedScouts(e);
 assert.equal(await reserveProvider(e,"jina",now+120000),false);
});

test("research adapters accept standard secret aliases but reject mismatched values",()=>{
 const e={...env,AION_TAVILY_KEY:undefined,TAVILY_API_KEY:"standard",FIRECRAWL_API_KEY:"fake-firecrawl"};
 assert.equal(researchKey(e,"tavily"),"standard");
 assert.equal(researchKey(e,"firecrawl"),"fake-firecrawl");
 assert.equal(researchKey({...e,AION_TAVILY_KEY:"different"},"tavily"),null);
 assert.equal(researchCredentialState({...e,AION_TAVILY_KEY:"different"},"tavily").aliasConflict,true);
 assert.equal(researchCredentialState(e,"tavily").keyPresent,true);
 assert.equal(researchKey({...e,AION_TAVILY_ZERO_SPEND:"no"},"tavily"),null);
 assert.equal(researchKey({...e,AION_POLLINATIONS_KEY:undefined,POLLINATIONS_API_KEY:"standard",AION_POLLINATIONS_ZERO_SPEND:"no"},"pollinations"),null);
});

const lyrEnv={...env,LYRENTH_API_KEY:"aiwk_test",AION_LYRENTH_ZERO_SPEND:"confirmed"};
function lyrQuota(now,used=0){return {tier:"free",unlimited:false,used,remaining:2000-used,limit:2000,period_start:new Date(now-86400000).toISOString(),resets_at:new Date(now+28*86400000).toISOString()}}
test("Lyrenth reads only a documented free account and a single allowed public page",async()=>{
 const now=Date.now();let calls=[];
 const fetcher=async(url,o)=>{calls.push(url);assert.equal(o.redirect,"error");assert.equal(o.headers.Authorization,"Bearer aiwk_test");
  if(url.endsWith("/quota")){assert.equal(o.method,"GET");return Response.json(lyrQuota(now))}
  assert.equal(url,"https://api.lyrenth.com/v1/aidocument");assert.deepEqual(JSON.parse(o.body),{url:"https://en.wikipedia.org/wiki/Animation",freshness_policy:"cache_first",max_tokens:2000});
  return Response.json({content:{markdown:"Animation is a method of creating moving images from successive frames."}})
 };
 assert.match(await lyrenthPage(lyrEnv,"https://en.wikipedia.org/wiki/Animation?token=private#fragment",fetcher,undefined,()=>now),/Animation/);
 assert.equal(calls.length,2);
 for(const bad of ["https://example.net/private","https://127.0.0.1/","https://en.wikipedia.org/wiki/Special:Random","https://en.wikipedia.org/wiki/Special%3ARandom","https://en.wikipedia.org/wiki/%ZZ","https://user:pass@en.wikipedia.org/wiki/Animation"]){
  assert.equal(lyrenthTarget(bad),null);await assert.rejects(lyrenthPage(lyrEnv,bad,()=>assert.fail("invalid target")));
 }
 for(const bad of [{AION_LYRENTH_ZERO_SPEND:"no"},{AION_LYRENTH_KEY:"aiwk_other"},{LYRENTH_API_KEY:"not-a-key"}])await assert.rejects(lyrenthPage({...lyrEnv,...bad},"https://example.com/",()=>assert.fail("invalid credential")));
});
test("Lyrenth rejects paid, stale, malformed and exhausted quota without reading a page",async()=>{
 const now=Date.now(),q=lyrQuota(now);
 for(const bad of [{...q,tier:"starter"},{...q,unlimited:true},lyrQuota(now,1900),{...q,remaining:1},{...q,resets_at:new Date(now-1).toISOString()},{...q,period_start:"wrong"},null]){
  let count=0;await assert.rejects(lyrenthPage(lyrEnv,"https://example.com/",async()=>{count++;return Response.json(bad)},undefined,()=>now),/lyrenth_free_quota_unavailable/);assert.equal(count,1);
 }
 for(const status of [401,402,429,202,503]){let count=0;await assert.rejects(lyrenthPage(lyrEnv,"https://example.com/",async()=>{count++;return count===1?Response.json(q):new Response("",{status})},undefined,()=>now),new RegExp(String(status)));assert.equal(count,2)}
 await assert.rejects(lyrenthPage(lyrEnv,"https://example.com/",async url=>url.endsWith("/quota")?Response.json(q):Response.json({content:{markdown:""}}),undefined,()=>now),/invalid_response/);
});
test("Lyrenth enrollment is diagnostic-first, bounded to 61 per day and honors manual disable",async()=>{
 const DB=database(),e={...lyrEnv,DB},now=Date.now(),day=new Date(now).toISOString().slice(0,10),start=Date.parse(day+"T00:00:00Z")+60000;
 await ensureInfrastructure(DB);await activateAttestedScouts(e);
 assert.equal(DB.sql.prepare("SELECT status FROM ai_infrastructure WHERE provider='lyrenth'").get().status,"diagnostic_pending");
 assert.equal(await reserveProvider(e,"lyrenth",start),false);
 assert.equal(await reserveProvider(e,"lyrenth",start,{diagnostic:true}),true);
 const diagnostic=researchDiagnosticProviders(e,async url=>url.endsWith("/quota")?Response.json(lyrQuota(Date.now())):Response.json({content:{markdown:"Example Domain is a public documentation domain."}})).find(p=>p.id.startsWith("lyrenth:"));
 assert.equal(await diagnostic.complete({}),'{"answer":42}');
 DB.sql.prepare("INSERT INTO ai_provider_diagnostics(provider,day,status,attempted_at,model) VALUES(?,?,'verified',?,?)").run("lyrenth",day,new Date(now).toISOString(),researchServices.lyrenth.model);
 DB.sql.prepare("UPDATE ai_infrastructure SET status='diagnostic_verified' WHERE provider='lyrenth'").run();
 for(let i=1;i<61;i++)assert.equal(await reserveProvider(e,"lyrenth",start+i*60000),true);
 assert.equal(await reserveProvider(e,"lyrenth",start+61*60000),false);
 DB.sql.prepare("UPDATE ai_infrastructure SET enabled=0 WHERE provider='lyrenth'").run();await activateAttestedScouts(e);
 assert.equal(await reserveProvider(e,"lyrenth",start+86400000),false);
});
