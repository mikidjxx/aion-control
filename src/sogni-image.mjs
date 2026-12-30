// Sogni's restricted-free API route: Krea 2 Turbo, prepaid Free Spark only.
// No chat/LLM, vendor model, subscription, purchase or automatic top-up endpoint.
export const SOGNI_MODEL="krea-2-turbo",SOGNI_LABEL="Sogni Krea 2 Turbo";
const BASE="https://api.sogni.ai",WORK="/v1/creative-agent/workflows",CAP=3,MONTH=380,KEEP=20,MAX=1000000,MAX_AGE=30*60000;
const JOBS="CREATE TABLE IF NOT EXISTS studio_sogni_jobs(id TEXT PRIMARY KEY,state TEXT NOT NULL,workflow TEXT,started_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,error TEXT)";
const BUDGET="CREATE TABLE IF NOT EXISTS studio_sogni_budget(period TEXT PRIMARY KEY,reserved INTEGER NOT NULL)";
export const sogniEnabled=env=>!!env.DB&&env.AION_SOGNI_FREE_ONLY==="true"&&typeof env.SOGNI_API_KEY==="string"&&/^[^\s]{1,2048}$/.test(env.SOGNI_API_KEY)&&env.AION_PAUSED!=="true"&&env.AION_STUDIO!=="false";
const dec=v=>typeof v==="string"&&/^\d{1,12}(?:\.\d{1,18})?$/.test(v)&&Number.isFinite(Number(v));
const zero=v=>dec(v)&&Number(v)===0;
export function sogniFreeBalance(balance,subscription){
 const b=balance?.data,s=subscription?.data?.subscription;
 if(balance?.status!=="success"||!dec(b?.spark?.net)||!zero(b?.spark?.premiumCredit)||!zero(b?.sogni?.net)||s?.active!==false||!["none","expired","canceled"].includes(s.status))return null;
 return Number(b.spark.net)>=KEEP+CAP?Number(b.spark.net):null;
}
function quoteCapacity(d){
 const raw=d?.estimatedCapacity;
 const v=raw&&typeof raw==="object"&&!Array.isArray(raw)?raw.totalWeightedUnits:raw;
 return typeof v==="number"&&Number.isFinite(v)?v:dec(v)?Number(v):null;
}
export function sogniQuoteError(result){
 const d=result?.data?.details??result?.data?.error?.details;
 if(result?.status!==400)return "sogni_http_"+result.status;
 if(quoteCapacity(d)>CAP)return "sogni_quote_above_cap";
 if(d?.confirmationRequired!==true)return "sogni_quote_confirmation_missing";
 const v=d?.estimatedCapacity;
 const kind=v===null?"null":Array.isArray(v)?"array":typeof v;
 const safe=kind==="object"?["weighted",quoteCapacity(d)===null?"unavailable":String(quoteCapacity(d)).replace(/[^a-zA-Z0-9_]/g,"_"),"totals",...Object.keys(v.totals??{}).filter(k=>/^[a-zA-Z][a-zA-Z0-9_]{0,39}$/.test(k)).slice(0,8).map(k=>{const n=v.totals[k];return k+"_"+((typeof n==="number"&&Number.isFinite(n)||dec(n))?String(n).replace(/[^a-zA-Z0-9_]/g,"_"):"non_numeric")})].join(","):typeof v==="number"&&Number.isFinite(v)||dec(v)?String(v):"unavailable";
 return "sogni_quote_capacity_invalid:"+kind+":"+safe;
}
const fail=e=>/^sogni_quote_capacity_invalid:(?:null|array|undefined|number|string|object|boolean):(?:unavailable|[a-z0-9_]+(?:,[a-z0-9_]+)*|-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)$/i.test(e?.message??"")?e.message:/^sogni_(?:http_\d{3}|unsafe_funding|preflight_transient|spark_cost_unverified|invalid_response|invalid_asset|estimate_unverified|quote_above_cap|quote_confirmation_missing|quote_capacity_invalid|quota|expired|workflow_failed|workflow_paused|workflow_cancelled|workflow_partial_failure|workflow_credit|workflow_cost_approval|workflow_permission|workflow_safety|workflow_invalid_input|workflow_unknown_status)$/.test(e?.message??"")?e.message:"sogni_request_failed";
async function bytes(r,max){
 if(!r.body||Number(r.headers.get("content-length"))>max)throw Error("sogni_invalid_response");
 const reader=r.body.getReader(),parts=[];let total=0;
 try{for(;;){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>max)throw Error("sogni_invalid_response");parts.push(value)}}finally{await reader.cancel().catch(()=>{})}
 const out=new Uint8Array(total);let at=0;for(const p of parts){out.set(p,at);at+=p.length}return out;
}
async function request(fetcher,key,path,body,id){
 const r=await fetcher(BASE+path,{method:body?"POST":"GET",redirect:"error",signal:AbortSignal.timeout(18000),headers:{Authorization:"Bearer "+key,Accept:"application/json",...(body?{"Content-Type":"application/json","Idempotency-Key":id}:{})},...(body?{body:JSON.stringify(body)}:{})});
 let data;try{data=JSON.parse(new TextDecoder().decode(await bytes(r,128000)))}catch{throw Error("sogni_http_"+r.status)}
 return {status:r.status,data};
}
export function sogniWorkflow(prompt,confirm,{defaultSize=false}={}){
 return {input:{title:"AION original background",steps:[{id:"image1",toolName:"generate_image",arguments:{prompt,model:SOGNI_MODEL,...(defaultSize?{}:{width:576,height:1024})}}]},token_type:"spark",billing_mode:"tokens",safe_content_filter:true,max_estimated_capacity_units:CAP,confirm_cost:confirm};
}
export function sogniQuoteAllowed(result){
 const d=result?.data?.details??result?.data?.error?.details;
 const capacity=quoteCapacity(d);
 return result?.status===400&&d?.confirmationRequired===true&&capacity!==null&&capacity>0&&capacity<=CAP;
}
function workflow(result){
 const w=result?.data?.data?.workflow;
 if(![200,201,202].includes(result?.status)||!w||typeof w.workflowId!=="string"||!/^[-_a-zA-Z0-9]{1,160}$/.test(w.workflowId)||typeof w.status!=="string")throw Error(result?.status>=400?"sogni_http_"+result.status:"sogni_invalid_response");
 return w;
}
// Current REST recipe exposes the generated image on the single step; older responses
// also expose the aggregate artifact array. Never pick an unrelated or ambiguous image.
export function sogniImageArtifacts(w){
 if(Array.isArray(w.steps)&&w.steps.length){
  if(w.steps.length!==1||w.steps[0]?.id&&w.steps[0].id!=="image1")throw Error("sogni_invalid_asset");
  if(Array.isArray(w.steps[0]?.artifacts)&&w.steps[0].artifacts.length)return w.steps[0].artifacts;
 }
 return w.artifacts;
}
// Keep only safe, actionable classifications; never copy arbitrary provider error text.
export function sogniWorkflowStatus(w){
 if(["queued","running","completed"].includes(w.status))return w.status;
 if(w.status==="waiting_for_user"){
  const reason={insufficient_credit:"workflow_credit",cost_approval_required:"workflow_cost_approval",permission_required:"workflow_permission",safety_review_required:"workflow_safety"}[w.waitingReason];
  return "sogni_"+(reason??"workflow_paused");
 }
 if(w.status==="cancelled")return "sogni_workflow_cancelled";
 if(w.status==="partial_failure")return "sogni_workflow_partial_failure";
 if(w.status==="failed"){
  const code=w.steps?.[0]?.error?.code??w.error?.code;
  if(["insufficient_credit","insufficient_funds"].includes(code))return "sogni_workflow_credit";
  if(["invalid_input","invalid_arguments","validation_error"].includes(code))return "sogni_workflow_invalid_input";
  if(["permission_required","permission_denied","model_not_allowed"].includes(code))return "sogni_workflow_permission";
  return "sogni_workflow_failed";
 }
 return "sogni_workflow_unknown_status";
}
async function fetchImage(fetcher,w){
 const artifacts=sogniImageArtifacts(w);
 if(!Array.isArray(artifacts)||artifacts.length!==1)throw Error("sogni_invalid_asset");
 const a=artifacts[0],kind=a?.mediaType??a?.kind??a?.type;
 if(kind!=="image"||typeof a.url!=="string")throw Error("sogni_invalid_asset");
 let u;try{u=new URL(a.url)}catch{throw Error("sogni_invalid_asset")}
 // The authenticated provider returns an opaque signed storage URL; never send API credentials to it.
 if(u.protocol!=="https:"||u.username||u.password||u.port||!u.hostname.includes(".")||/^(?:\d|\[)|\.local$|\.internal$|\.localhost$/i.test(u.hostname))throw Error("sogni_invalid_asset");
 const r=await fetcher(u.href,{redirect:"error",signal:AbortSignal.timeout(20000)});
 if(!r.ok||!/^image\/(?:png|jpeg|webp)(?:;|$)/i.test(r.headers.get("content-type")??""))throw Error("sogni_invalid_asset");
 const b=await bytes(r,MAX),ascii=x=>String.fromCharCode(...x);
 if(b.length<32||!(ascii(b.slice(0,8))==="\x89PNG\r\n\x1a\n"||b[0]===255&&b[1]===216&&b[2]===255||ascii(b.slice(0,4))==="RIFF"&&ascii(b.slice(8,12))==="WEBP"))throw Error("sogni_invalid_asset");
 let out="";for(let i=0;i<b.length;i+=8190)out+=btoa(ascii(b.subarray(i,i+8190)));return out;
}
const unavailable=error=>({state:"unavailable",error});
export async function sogniImageStep(env,id,prompt,{fetcher=fetch,clock=Date.now,defaultSize=false}={}){
 if(!sogniEnabled(env)||!/^[-a-zA-Z0-9_]{1,100}$/.test(id)||typeof prompt!=="string"||!prompt.trim()||prompt.length>4000)return unavailable("sogni_not_configured");
 const db=env.DB,key=env.SOGNI_API_KEY,now=clock();
 await db.prepare(JOBS).run();await db.prepare(BUDGET).run();
 await db.prepare("UPDATE studio_sogni_jobs SET state='failed',error='sogni_expired',updated_at=? WHERE state IN ('claiming','pending') AND started_at<=?").bind(now,now-MAX_AGE).run();
 const row=await db.prepare("SELECT * FROM studio_sogni_jobs WHERE id=?").bind(id).first();
 const recoverable=row?.state==="failed"&&row.error==="sogni_preflight_transient";
 if(row?.state==="failed"&&(!recoverable||now-row.updated_at<60000))return unavailable(row.error);
 if(row?.state==="claiming")return {state:"pending"};
 if(row&&(row.state==="pending"||row.state==="ready")){
  if(row.state==="pending"&&now-row.updated_at<60000)return {state:"pending"};
  try{const w=workflow(await request(fetcher,key,WORK+"/"+row.workflow));
   if(w.workflowId!==row.workflow)throw Error("sogni_invalid_response");
   const status=sogniWorkflowStatus(w);
   if(status==="completed"){const image=await fetchImage(fetcher,w);await db.prepare("UPDATE studio_sogni_jobs SET state='ready',error=NULL,updated_at=? WHERE id=?").bind(now,id).run();return {state:"ready",image}}
   if(["queued","running","sogni_workflow_unknown_status"].includes(status)){await db.prepare("UPDATE studio_sogni_jobs SET error=?,updated_at=? WHERE id=?").bind(status==="sogni_workflow_unknown_status"?status:null,now,id).run();return {state:"pending",...(status==="sogni_workflow_unknown_status"?{error:status}:{})}}
   throw Error(status);
  }catch(e){const error=fail(e);if(row.state==='pending'&&/^(sogni_http_(?:408|429|5[0-9]{2})|sogni_request_failed)$/.test(error)){await db.prepare("UPDATE studio_sogni_jobs SET error=?,updated_at=? WHERE id=? AND state='pending'").bind(error,now,id).run();return {state:'pending',error};}await db.prepare("UPDATE studio_sogni_jobs SET state='failed',error=?,updated_at=? WHERE id=?").bind(error,now,id).run();return unavailable(error)}
 }
 // One admitted workflow at a time; a new scene never overwrites an earlier submission.
 const claim=recoverable?await db.prepare("UPDATE studio_sogni_jobs SET state='claiming',error=NULL,started_at=?,updated_at=? WHERE id=? AND state='failed' AND error='sogni_preflight_transient' AND updated_at=? AND NOT EXISTS(SELECT 1 FROM studio_sogni_jobs WHERE state IN ('claiming','pending'))").bind(now,now,id,row.updated_at).run():await db.prepare("INSERT OR IGNORE INTO studio_sogni_jobs(id,state,started_at,updated_at) SELECT ?,'claiming',?,? WHERE NOT EXISTS(SELECT 1 FROM studio_sogni_jobs WHERE state IN ('claiming','pending'))").bind(id,now,now).run();
 if(!claim.meta?.changes)return unavailable("sogni_busy");
 try{
  let b,s;
  try{b=await request(fetcher,key,"/v4/account/balance");s=await request(fetcher,key,"/v1/subscriptions/status");}
  catch(e){if(!/^sogni_http_/.test(e?.message??"")||/^sogni_http_(?:408|5[0-9]{2})$/.test(e.message))throw Error("sogni_preflight_transient");throw e}
  if([b.status,s.status].some(n=>n===408||n>=500))throw Error("sogni_preflight_transient");
  if(b.status!==200||s.status!==200||sogniFreeBalance(b.data,s.data)===null)throw Error("sogni_unsafe_funding");
  const period=new Date(now).toISOString().slice(0,7),res=await db.prepare("INSERT INTO studio_sogni_budget VALUES(?,?) ON CONFLICT(period) DO UPDATE SET reserved=reserved+excluded.reserved WHERE reserved+excluded.reserved<=?").bind(period,CAP,MONTH).run();
  if(!res.meta?.changes)throw Error("sogni_quota");
  const quote=await request(fetcher,key,WORK,sogniWorkflow(prompt,false,{defaultSize}),"aion-sogni-"+id+"-quote");
  let w;if([200,201,202].includes(quote.status))w=workflow(quote);
  else{
   if(!sogniQuoteAllowed(quote))throw Error(sogniQuoteError(quote));
   // Only the restricted free model is admitted; balance and subscription are rechecked before confirmation.
   // Re-check the prepaid balance immediately before admitting positive estimated work.
   const fresh=await request(fetcher,key,"/v4/account/balance"),freshSubscription=await request(fetcher,key,"/v1/subscriptions/status");
   if(fresh.status!==200||freshSubscription.status!==200||sogniFreeBalance(fresh.data,freshSubscription.data)===null)throw Error("sogni_unsafe_funding");
   w=workflow(await request(fetcher,key,WORK,sogniWorkflow(prompt,true,{defaultSize}),"aion-sogni-"+id+"-render"));
  }
  await db.prepare("UPDATE studio_sogni_jobs SET state='pending',workflow=?,updated_at=? WHERE id=? AND state='claiming'").bind(w.workflowId,now,id).run();return {state:"pending"};
 }catch(e){const error=fail(e);await db.prepare("UPDATE studio_sogni_jobs SET state='failed',error=?,updated_at=? WHERE id=?").bind(error,clock(),id).run();return unavailable(error)}
}
export async function drawSogni(env,episode,name,attempt,prompt,opts={}){
 if(!sogniEnabled(env))return unavailable("sogni_not_configured");
 try{if(!await env.DB.prepare("SELECT 1 FROM studio_media_checks WHERE capability='sogni_image' AND model=? AND state='verified'").bind(SOGNI_MODEL).first())return unavailable("sogni_not_verified");
 return await sogniImageStep(env,"ep-"+episode+"-"+name+"-"+attempt,prompt,opts)}catch{return unavailable("sogni_request_failed")}
}
