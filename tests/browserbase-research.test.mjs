import test from "node:test";
import assert from "node:assert/strict";
import {researchKey,browserbaseSearch,browserbaseFetch,researchDiagnosticProviders} from "../manager/research-services.mjs";
import {toolAssignment,studioCanPerform} from "../manager/provider-specialization.mjs";
const env={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_BROWSERBASE_ZERO_SPEND:"confirmed",BROWSERBASE_API_KEY:"fixture"};
const json=x=>Response.json(x);
test("shared confirmation and secret gate both separate Browserbase quotas",()=>{
 for(const n of ["browserbase_search","browserbase_fetch"]){
  assert.equal(researchKey(env,n),"fixture");
  assert.equal(researchKey({...env,AION_BROWSERBASE_ZERO_SPEND:"no"},n),null);
  assert.equal(researchKey({...env,AION_BROWSERBASE_KEY:"other"},n),null);
  assert.equal(researchKey({...env,AION_PAUSED:"true"},n),null);
 }
});
test("Browserbase Search stays on included Fast and validates response",async()=>{
 const rows=await browserbaseSearch(env,"Wikipedia public encyclopedia",async(url,req)=>{
  assert.equal(url,"https://api.browserbase.com/v1/search");
  assert.equal(req.headers["x-bb-api-key"],"fixture");
  assert.deepEqual(JSON.parse(req.body),{query:"Wikipedia public encyclopedia",provider:"parallel",mode:"fast",numResults:3});
  return json({provider:"parallel",mode:"fast",results:[{url:"https://example.com/",title:"Example"}]});
 });
 assert.equal(rows[0].title,"Example");
 await assert.rejects(browserbaseSearch(env,"Wikipedia public encyclopedia",async()=>json({provider:"exa",mode:"deep",results:[]})),/invalid_response/);
});
test("Browserbase Fetch is raw public read-only without costly capabilities",async()=>{
 let calls=0;
 const read=async(url,req)=>{
  calls++;assert.equal(url,"https://api.browserbase.com/v1/fetch");
  assert.deepEqual(JSON.parse(req.body),{url:"https://example.com/",format:"raw",proxies:false,allowRedirects:false,allowInsecureSsl:false,allowedDomains:["example.com"]});
  return json({statusCode:200,encoding:"utf-8",contentType:"text/html; charset=utf-8",content:"<title>Example Domain</title><p>Example Domain</p>"});
 };
 assert.match(await browserbaseFetch(env,"https://example.com/?token=private#hidden",read),/Example Domain/);
 await assert.rejects(browserbaseFetch(env,"https://127.0.0.1/",read),/invalid_response/);
 await assert.rejects(browserbaseFetch(env,"https://user:pass@example.com/",read),/invalid_response/);
 assert.equal(calls,1);
 const diag=researchDiagnosticProviders(env,read).find(x=>x.id.startsWith("browserbase_fetch:"));
 assert.equal(await diag.complete({}),'{"answer":42}');
});
test("specialized tools never qualify as a language model purely through profession assignment",()=>{
 assert.ok(toolAssignment("tripo").roles.includes("disegnatore"));
 assert.equal(studioCanPerform({capabilities:toolAssignment("tripo").operations},"disegnatore"),false);
 assert.deepEqual(toolAssignment("shotstack").roles,["montatore"]);
});
