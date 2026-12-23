import {reserveProvider} from "../manager/provider-quota.mjs";
const base="https://oai.aihorde.net/v1";
export async function publicReason(env,agent,results,fetcher=fetch){
 if(env.AION_HORDE_ENABLED!=="true")return {status:"disabled"};
 try{
 const models=await fetcher(base+"/models",{redirect:"manual",signal:AbortSignal.timeout(8000)});
 if(!models.ok)return {status:"unavailable",http:models.status};
 const list=(await models.json()).data??[];
 const model=list.find(x=>x.id===env.AION_HORDE_MODEL)?.id??list.find(x=>typeof x.id==="string")?.id;
 if(!model)return {status:"no_model"};
 // Only public source names and availability; never secrets, wallet data or private records.
 const evidence=results.slice(0,8).map(r=>({source:String(r.name).slice(0,80),available:!!r.data}));
 if(!await reserveProvider(env,"ai_horde"))return {status:"quota_unavailable"};
 const response=await fetcher(base+"/chat/completions",{method:"POST",redirect:"manual",headers:{"Authorization":"Bearer 0000000000","Content-Type":"application/json"},signal:AbortSignal.timeout(25000),body:JSON.stringify({model,max_tokens:200,temperature:0.2,messages:[{role:"system",content:"Suggest one safe next research step in Italian. Never claim payment, permission or execution. Advice only."},{role:"user",content:JSON.stringify({agent,evidence})}]})});
 if(!response.ok)return {status:"unavailable",http:response.status};
 const advice=(await response.json()).choices?.[0]?.message?.content;
 return typeof advice==="string"&&advice.trim()?{status:"advice",model,advice:advice.slice(0,2000),authorizedAction:false}:{status:"invalid_response"};
 }catch(e){return {status:"unavailable",error:"provider_error"}}
}
