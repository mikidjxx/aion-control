import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {sogniFreeBalance,sogniWorkflow,sogniQuoteAllowed,sogniImageStep,SOGNI_MODEL,sogniImageArtifacts,sogniWorkflowStatus} from "../src/sogni-image.mjs";
const now=Date.now();
const balance=(net="400",premiumCredit="0",sogni="0")=>({status:"success",data:{spark:{net,premiumCredit},sogni:{net:sogni}}});
const sub=active=>({data:{subscription:{active,status:active?"active":"none"}}});
function fixture(){
 const sql=new DatabaseSync(":memory:");const DB={prepare(q){const s=sql.prepare(q);return {bind(...args){return {async run(){return {meta:s.run(...args)}},async first(){return s.get(...args)??null}}},async run(){return {meta:s.run()}}}}};
 return {sql,env:{DB,SOGNI_API_KEY:"fake-key",AION_SOGNI_FREE_ONLY:"true"}};
}
test("Free Spark only, no paid assets or plan and a 20 Spark reserve",()=>{assert.equal(sogniFreeBalance(balance(),sub(false)),400);for(const b of [balance("22"),balance("400","1"),balance("400","0","1"),balance("NaN"),balance("400",undefined)]){if(b.data.spark.premiumCredit===undefined)assert.equal(sogniFreeBalance(b,sub(false)),null);else if(b.data.spark.net!=="400"||b.data.spark.premiumCredit!=="0"||b.data.sogni.net!=="0")assert.equal(sogniFreeBalance(b,sub(false)),null)}assert.equal(sogniFreeBalance(balance(),sub(true)),null)});
test("Exact one-step Krea, no chat or paid fallback, hard cap and explicit quote",()=>{const x=sogniWorkflow("original valley",false);assert.equal(x.input.steps.length,1);assert.equal(x.input.steps[0].arguments.model,SOGNI_MODEL);assert.equal(x.token_type,"spark");assert.equal(x.billing_mode,"tokens");assert.equal(x.confirm_cost,false);assert.equal(x.max_estimated_capacity_units,3);assert.equal(sogniQuoteAllowed({status:400,data:{details:{confirmationRequired:true,estimatedCapacity:2.43}}}),true);for(const amount of ["2.43",{totalWeightedUnits:2.43},{totalWeightedUnits:"2.43"}])assert.equal(sogniQuoteAllowed({status:400,data:{details:{confirmationRequired:true,estimatedCapacity:amount}}}),true);for(const amount of [4,0,"4",null,{totalWeightedUnits:4},{totals:{}}])assert.equal(sogniQuoteAllowed({status:400,data:{details:{confirmationRequired:true,estimatedCapacity:amount}}}),false)});
test("A confirmed workflow is submitted once, polled after a minute and decoded without forwarding the key",async()=>{const {env,sql}=fixture(),calls=[];let current=now;const png=new Uint8Array(64);png.set([137,80,78,71,13,10,26,10]);const fetcher=async(url,o)=>{calls.push([url,o.method]);if(url==="https://storage.example/file.png?sig=abc"){assert.equal(o.headers,undefined);return new Response(png,{headers:{"Content-Type":"image/png"}})}
 assert.equal(o.headers.Authorization,"Bearer fake-key");if(url.endsWith("/balance"))return Response.json(balance());if(url.endsWith("/subscriptions/status"))return Response.json(sub(false));
 if(o.method==="POST"){const body=JSON.parse(o.body);assert.equal(body.input.steps[0].arguments.model,SOGNI_MODEL);if(!body.confirm_cost)return Response.json({details:{confirmationRequired:true,estimatedCapacity:2.43}},{status:400});return Response.json({data:{workflow:{workflowId:"wf_123",status:"queued"}}},{status:201})}
 return Response.json({data:{workflow:{workflowId:"wf_123",status:"completed",artifacts:[{kind:"image",url:"https://storage.example/file.png?sig=abc"}]}}})};
 const opts={fetcher,clock:()=>current};assert.equal((await sogniImageStep(env,"ep-1-s01-0","scene",opts)).state,"pending");assert.equal((await sogniImageStep(env,"ep-1-s01-0","scene",opts)).state,"pending");assert.equal((await sogniImageStep(env,"ep-1-s02-0","scene",opts)).error,"sogni_busy");current+=61000;
 assert.equal((await sogniImageStep(env,"ep-1-s01-0","scene",opts)).state,"ready");assert.equal(calls.filter(x=>x[1]==="POST").length,2);assert.equal(sql.prepare("SELECT reserved FROM studio_sogni_budget").get().reserved,3)});
test("Paid balance or excessive estimate stops without generating",async()=>{for(const scenario of ["premium","estimate"]){const {env}=fixture();let render=0;const fetcher=async(url,o)=>{if(url.endsWith("/balance"))return Response.json(balance("400",scenario==="premium"?"2":"0"));if(url.endsWith("/subscriptions/status"))return Response.json(sub(false));const body=JSON.parse(o.body);if(body.confirm_cost)render++;return Response.json({details:{confirmationRequired:true,estimatedCapacity:10}},{status:400})};assert.equal((await sogniImageStep(env,"bad-"+scenario,"scene",{fetcher,clock:()=>now})).state,"unavailable");assert.equal(render,0)}});

test("Sogni accepts the documented step artifact and retains the legacy aggregate form",async()=>{
 const {env,sql}=fixture();let current=now,posts=0,downloads=0;
 const png=new Uint8Array(64);png.set([137,80,78,71,13,10,26,10]);
 const fetcher=async(url,o)=>{
  if(url==="https://storage.example/step.png"){downloads++;assert.equal(o.headers,undefined);return new Response(png,{headers:{"Content-Type":"image/png"}})}
  if(url.endsWith("/balance"))return Response.json(balance());
  if(url.endsWith("/subscriptions/status"))return Response.json(sub(false));
  if(o.method==="POST"){posts++;return Response.json({data:{workflow:{workflowId:"wf_step",status:"queued"}}},{status:201})}
  return Response.json({data:{workflow:{workflowId:"wf_step",status:"completed",artifacts:[],steps:[{id:"image1",artifacts:[{mediaType:"image",url:"https://storage.example/step.png"}]}]}}});
 };
 const opts={fetcher,clock:()=>current};assert.equal((await sogniImageStep(env,"step-1","scene",opts)).state,"pending");
 current+=60000;assert.equal((await sogniImageStep(env,"step-1","scene",opts)).state,"ready");assert.equal(posts,1);assert.equal(downloads,1);
 assert.equal(sql.prepare("SELECT reserved FROM studio_sogni_budget").get().reserved,3);
 assert.throws(()=>sogniImageArtifacts({steps:[{id:"unrelated",artifacts:[]}]}),/invalid_asset/);
});
test("Sogni classifies funding, approval, terminal status and unknown state without raw error text",()=>{
 assert.equal(sogniWorkflowStatus({status:"waiting_for_user",waitingReason:"insufficient_credit"}),"sogni_workflow_credit");
 assert.equal(sogniWorkflowStatus({status:"waiting_for_user",waitingReason:"cost_approval_required"}),"sogni_workflow_cost_approval");
 assert.equal(sogniWorkflowStatus({status:"failed",steps:[{error:{code:"invalid_arguments",message:"private"}}]}),"sogni_workflow_invalid_input");
 assert.equal(sogniWorkflowStatus({status:"cancelled"}),"sogni_workflow_cancelled");
 assert.equal(sogniWorkflowStatus({status:"partial_failure"}),"sogni_workflow_partial_failure");
 assert.equal(sogniWorkflowStatus({status:"new_status"}),"sogni_workflow_unknown_status");
});

test("Sogni retries read-only preflight after sixty seconds, without reserving or duplicating a workflow",async()=>{
 const {env,sql}=fixture();let t=now,posts=0,calls=0;
 const fetcher=async(url,o)=>{calls++;if(url.endsWith("/balance"))return calls===1?new Response("unavailable",{status:503}):Response.json(balance());if(url.endsWith("/subscriptions/status"))return Response.json(sub(false));posts++;return Response.json({data:{workflow:{workflowId:"wf_recovered",status:"queued"}}},{status:201})};
 const opts={fetcher,clock:()=>t};
 assert.equal((await sogniImageStep(env,"safe-1","scene",opts)).error,"sogni_preflight_transient");assert.equal(sql.prepare("SELECT COUNT(*) n FROM studio_sogni_budget").get().n,0);
 t+=59999;assert.equal((await sogniImageStep(env,"safe-1","scene",opts)).error,"sogni_preflight_transient");assert.equal(calls,1);
 t++;assert.equal((await sogniImageStep(env,"safe-1","scene",opts)).state,"pending");assert.equal(posts,1);assert.equal(sql.prepare("SELECT reserved FROM studio_sogni_budget").get().reserved,3);
});
test("Sogni does not replay an uncertain workflow POST",async()=>{
 const {env}=fixture();let t=now,posts=0;
 const fetcher=async(url,o)=>{if(url.endsWith("/balance"))return Response.json(balance());if(url.endsWith("/subscriptions/status"))return Response.json(sub(false));posts++;throw new TypeError("network")};
 const opts={fetcher,clock:()=>t};assert.equal((await sogniImageStep(env,"uncertain-1","scene",opts)).error,"sogni_request_failed");t+=60000;assert.equal((await sogniImageStep(env,"uncertain-1","scene",opts)).error,"sogni_request_failed");assert.equal(posts,1);
});

test("Sogni recovery diagnostic uses the documented minimal Krea recipe without altering free guards",()=>{
 const x=sogniWorkflow("original valley",false,{defaultSize:true});
 assert.deepEqual(x.input.steps[0].arguments,{prompt:"original valley",model:SOGNI_MODEL});
 assert.equal(x.confirm_cost,false);assert.equal(x.max_estimated_capacity_units,3);
 assert.equal(x.token_type,"spark");
 assert.equal(sogniWorkflow("original valley",true).input.steps[0].arguments.width,576);
});
