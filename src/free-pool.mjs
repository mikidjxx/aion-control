import {account,ranked} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {parseReview,buildBrief} from "./adviser.mjs";
// Enable only after confirming the account is free-only, no billing and permitted use.
const providers=[
 {id:"groq",key:"GROQ_API_KEY",url:"https://api.groq.com/openai/v1/chat/completions",model:"openai/gpt-oss-20b",cap:24},
 {id:"gemini",key:"GEMINI_API_KEY",url:"https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",model:"gemini-2.5-flash-lite",cap:24},
 {id:"openrouter",key:"OPENROUTER_API_KEY",url:"https://openrouter.ai/api/v1/chat/completions",model:"openrouter/free",cap:24}
];
export async function poolReason(env,agent,results,slot,context={}){
 const day=new Date().toISOString().slice(0,10);
 const brief=context.brief??buildBrief(agent,context.execution);
 const attempts=[];
 if(!brief.items.length)return {status:"no_candidates",attempts,authorizedAction:false};
 const fetcher=context.fetcher??fetch;
 let ordered=providers.map((_,i)=>providers[(i+Math.floor(slot/5))%providers.length]);
 const dynamic=env.AION_D1_ROUTING==="yes";
 if(dynamic){
  const names=await ranked(env.DB);
  ordered=names.map(name=>providers.find(p=>p.id===name)).filter(Boolean);
 }
 for(const p of ordered){
 if(p.id==="groq"&&!dynamic)continue; // Shared token ceilings require the reviewed D1 registry.
 if(env["AION_"+p.id.toUpperCase()+"_FREE_VERIFIED"]!=="true"||!env[p.key])continue;
 const hour=new Date().toISOString().slice(0,13),id="pool:"+p.id+":"+(dynamic?new Date().toISOString().slice(0,16)+":"+agent:hour);
 if(!dynamic){
 const count=await env.DB.prepare("SELECT COUNT(*) AS n FROM agent_runs WHERE id LIKE ?").bind("pool:"+p.id+":"+day+"%").first();
 if(count.n>=p.cap)continue;
 }
 const now=new Date().toISOString();
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"Free Pool",now,"running","{}").run();
 if(!lock.meta.changes)continue;
 let outcome;
 let model=p.model;
 try{
 // Use the official free-only router; no manually selected vision or expired variants.
 const tokenReserve=new TextEncoder().encode(JSON.stringify(brief.messages)).length+2248;
 if(p.id==="groq"&&tokenReserve>7600)throw Error("provider_quota");
 if(!await reserveProvider(env,p.id,Date.now(),{tokenReserve}))throw Error("provider_quota");
 outcome=await account(env,p.id,async measure=>{
 const r=await fetcher(p.url,{method:"POST",redirect:"manual",signal:AbortSignal.timeout(60000),headers:{Authorization:"Bearer "+env[p.key],"Content-Type":"application/json"},body:JSON.stringify({model,max_tokens:2048,messages:brief.messages,...(p.id==="openrouter"?{provider:{allow_fallbacks:false,max_price:{prompt:0,completion:0}}}:{})})});
 if(!r.ok)throw Error("HTTP "+r.status);
 const d=await r.json();
 measure(d?.usage);
 return {...parseReview(d?.choices?.[0]?.message?.content,brief),provider:p.id,model:String(d.model??model).slice(0,120)};
 });
 }catch(e){outcome={status:"unavailable",provider:p.id,model,error:/^(HTTP [0-9]{3}|invalid_response|unsupported_evidence)$/.test(e?.message)?e.message:"provider_error",authorizedAction:false}}
 attempts.push({provider:p.id,status:outcome.status,error:outcome.error});
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),outcome.status,JSON.stringify(outcome),id).run();
 if(outcome.status==="advice"||attempts.length>=2)return {...outcome,attempts};
 }
 return {status:attempts.length?"unavailable":"local_fallback",attempts,authorizedAction:false};
}
