import {readFocus} from "./focus.mjs";
import {nearLimit} from "./usage-meter.mjs";
// Fixed read-only diagnostics. Neither a generic proxy nor a resource launch API.
const SATURN="https://app.community.saturnenterprise.io/api";
const STUDIO="https://aionstudio-aionstudio.ms.show";
const GRADIO=STUDIO+"/gradio_api/call/gpu_check";
const HOUR=3600000,MAX=32768;
export const COMPUTE_PATHS=Object.freeze(["/api/compute/saturn","/api/compute/modelscope"]);
export function computeConfiguration(env){
 return {saturn:{configured:!!env.SATURN_TOKEN,executionEnabled:false,billingVerified:false},
  modelscope:{configured:true,executionEnabled:false,billingVerified:false,studio:"https://www.modelscope.ai/studios/aionstudio/AIONstudio"}};
}
async function request(fetcher,url,options={}){
 const r=await fetcher(url,{...options,redirect:"error",signal:AbortSignal.timeout(22000)});
 if(!r.ok||r.status===204)throw Error("http_"+r.status);
 if(!r.body)throw Error("invalid_response");
 const reader=r.body.getReader(),decoder=new TextDecoder();let total=0,s="";
 try{while(true){const {done,value}=await reader.read();if(done)break;total+=value.byteLength;if(total>MAX)throw Error("response_too_large");s+=decoder.decode(value,{stream:true})}return s+decoder.decode()}
 finally{try{await reader.cancel()}catch{}}
}
const decode=s=>{try{return JSON.parse(s)}catch{throw Error("invalid_response")}};
const reason=e=>/^(http_[1-5][0-9]{2}|invalid_response|response_too_large)$/.test(e?.message)?e.message:"network_or_timeout";
const base=(provider,status,extra={})=>({provider,status,executionEnabled:false,billingVerified:false,...extra});
const amount=v=>typeof v==="number"&&Number.isFinite(v)&&v>=0?v:null;
export async function probeSaturn(env,{fetcher=fetch,now=Date.now()}={}){
 if(!env.SATURN_TOKEN)return base("saturn","missing_token");
 const options={method:"GET",headers:{Authorization:"Bearer "+env.SATURN_TOKEN,Accept:"application/json"}};
 try{
  const user=decode(await request(fetcher,SATURN+"/user",options));
  if(!user||typeof user.id!=="string"||!user.id)throw Error("invalid_response");
  if(user.active===false||user.locked===true)return base("saturn","account_inactive");
 }catch(e){return base("saturn","failed",{error:reason(e)})}
 try{
  const t=new Date(now),start=new Date(Date.UTC(t.getUTCFullYear(),t.getUTCMonth(),1));
  const q=new URLSearchParams({start:start.toISOString(),end:t.toISOString()});
  const u=decode(await request(fetcher,SATURN+"/user/usage/aggregated?"+q,options));
  if(!u||Array.isArray(u)||typeof u!=="object")throw Error("invalid_response");
  const reported={hoursDay:amount(u.hours_per_day),hoursMonth:amount(u.hours_per_month),hoursForever:amount(u.hours_forever)};
  return base("saturn","authenticated",{usageStatus:Object.values(reported).some(v=>v!==null)?"reported":"unavailable",reported});
 }catch(e){return base("saturn","authenticated",{usageStatus:"unavailable",usageError:reason(e)})}
}
export async function probeModelScope(_env,{fetcher=fetch}={}){
 try{
  const job=decode(await request(fetcher,GRADIO,{method:"POST",headers:{"Content-Type":"application/json"},body:'{"data":[]}'}));
  if(typeof job?.event_id!=="string"||!/^[a-zA-Z0-9_-]{8,80}$/.test(job.event_id))throw Error("invalid_response");
  const stream=await request(fetcher,GRADIO+"/"+job.event_id,{method:"GET",headers:{Accept:"text/event-stream"}});
  const complete=stream.replace(/\r\n/g,"\n").split("\n\n").find(x=>/^event: complete$/m.test(x));
  const data=complete?.split("\n").filter(l=>l.startsWith("data:")).map(l=>l.slice(5).trim()).join("\n");
  if(!data)throw Error("invalid_response");
  const values=decode(data),report=Array.isArray(values)&&typeof values[0]==="string"?values[0]:"";
  if(!report.startsWith("AIONSTUDIO | Runtime diagnostic\n"))throw Error("invalid_response");
  if(report.includes("CUDA smoke test: PASS"))return base("modelscope","gpu_verified");
  if(report.includes("CUDA is not available in this request."))return base("modelscope","cpu_only");
  return base("modelscope","runtime_unverified");
 }catch(e){return base("modelscope","failed",{error:reason(e)})}
}
const schema="CREATE TABLE IF NOT EXISTS external_compute_checks (provider TEXT PRIMARY KEY, checked_at INTEGER NOT NULL, state TEXT NOT NULL, result TEXT NOT NULL)";
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export async function computeDiagnosticRequest({env,request},{now=Date.now(),fetcher=fetch}={}){
 const path=new URL(request.url).pathname,provider=path.split("/").pop();
 if(!COMPUTE_PATHS.includes(path))return reply({error:"Not found"},404);
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 if(request.method!=="POST")return reply({error:"Method not allowed"},405);
 if(!env.DB)return reply({error:"Database unavailable"},503);
 if(provider==="saturn"&&!env.SATURN_TOKEN)return reply(base(provider,"missing_token"));
 try{
  if(env.AION_PAUSED==="true"||await readFocus(env.DB)==="paused"||(env.AION_CLOUDFLARE_PLAN!=="paid"&&await nearLimit(env.DB,now)))return reply(base(provider,"paused"),503);
  await env.DB.prepare(schema).run();
  const reserved=await env.DB.prepare("INSERT INTO external_compute_checks(provider,checked_at,state,result) VALUES (?,?,'running','{}') ON CONFLICT(provider) DO UPDATE SET checked_at=excluded.checked_at,state='running',result='{}' WHERE external_compute_checks.checked_at<=excluded.checked_at-3600000").bind(provider,now).run();
  if(Number(reserved.meta?.changes)!==1){
   const row=await env.DB.prepare("SELECT checked_at,state,result FROM external_compute_checks WHERE provider=?").bind(provider).first();
   if(!row)return reply(base(provider,"unavailable"),503);
   if(row.state==="running")return reply(base(provider,"running",{cached:true,checkedAt:row.checked_at}));
   return reply({...decode(row.result),cached:true,checkedAt:row.checked_at});
  }
  const result=await (provider==="saturn"?probeSaturn:probeModelScope)(env,{fetcher,now});
  await env.DB.prepare("UPDATE external_compute_checks SET state='done',result=? WHERE provider=? AND checked_at=?").bind(JSON.stringify(result),provider,now).run();
  return reply({...result,checkedAt:now,nextCheckAt:now+HOUR});
 }catch{return reply(base(provider,"unavailable"),503)}
}
