import {account} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
import {specialists,parseReview,buildBrief} from "./adviser.mjs";
import {reviewEvidence} from "./execution-intelligence.mjs";
export async function cloudCompute(env,agent,results,slot,brief=buildBrief(agent,reviewEvidence(results))){
 if(!brief.items.length)return {status:"no_candidates"};
 if(env.AION_CF_FREE_VERIFIED!=="true"||!env.AI)return {status:"disabled"};
 const now=new Date().toISOString(),id="cf-gpu:"+now.slice(0,13)+":"+agent;
 const lock=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,"GPU Compute",now,"running","{}").run();
 if(!lock.meta.changes)return {status:"quota_reserved"};
 const model=(env.AION_CF_SPECIALISTS==="true"&&specialists[agent])||env.AION_AI_MODEL||specialists["Crypto Work"];
 let outcome,timer;
 try{
  if(!await reserveProvider(env,"cloudflare"))throw Error("provider_quota");
 outcome=await account(env,"cloudflare",async measure=>{
  const d=await Promise.race([env.AI.run(model,{messages:brief.messages,max_tokens:2048}),new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error("timeout")),60000)})]);
  const raw=d?.response??d?.choices?.[0]?.message?.content??d?.output_text;
  const answer=Array.isArray(raw)?raw.map(x=>typeof x==="string"?x:x?.text??"").join(""):raw;
  measure(d?.usage);
 return {...parseReview(answer,brief),provider:"Cloudflare",model};
 });
 }catch(e){outcome={status:"unavailable",provider:"Cloudflare",model,error:["timeout","unsupported_evidence","invalid_response"].includes(e?.message)?e.message:"provider_error",authorizedAction:false}}
 finally{clearTimeout(timer)}
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),outcome.status,JSON.stringify(outcome),id).run();
 return outcome;
}
