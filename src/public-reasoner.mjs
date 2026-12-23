import {account,inventory} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
const base="https://oai.aihorde.net/v1";
export async function publicReason(env,agent,results,fetcher=fetch){
 if(env.AION_HORDE_ENABLED!=="true"||env.AION_PAUSED==="true")return {status:"disabled"};
 try{
 if(env.AION_D1_ROUTING==="yes"&&!(await inventory(env.DB)).some(p=>p.provider==="ai_horde"&&p.eligible))return {status:"quota_unavailable"};
 const models=await fetcher(base+"/models",{redirect:"manual",signal:AbortSignal.timeout(8000)});
 if(!models.ok)return {status:"unavailable",http:models.status};
 const list=(await models.json()).data??[];
 const model=list.find(x=>x.id===env.AION_HORDE_MODEL)?.id??list.find(x=>typeof x.id==="string")?.id;
 if(!model)return {status:"no_model"};
 // Only public source names and availability; never secrets, wallet data or private records.
 const evidence=results.slice(0,8).map(r=>({source:String(r.name).slice(0,80),available:!!r.data}));
 if(!await reserveProvider(env,"ai_horde"))return {status:"quota_unavailable"};
 return await account(env,"ai_horde",async measure=>{
 const response=await fetcher(base+"/chat/completions",{method:"POST",redirect:"manual",headers:{"Authorization":"Bearer 0000000000","Content-Type":"application/json"},signal:AbortSignal.timeout(25000),body:JSON.stringify({model,max_tokens:200,temperature:0.2,messages:[{role:"system",content:"Suggest one safe next research step in Italian. Never claim payment, permission or execution. Advice only."},{role:"user",content:JSON.stringify({agent,evidence})}]})});
 if(!response.ok)throw Error("HTTP "+response.status);
 const data=await response.json();measure(data.usage);
 const advice=data.choices?.[0]?.message?.content;
 if(typeof advice!=="string"||!advice.trim())throw Error("invalid_response");
 return {status:"advice",model,advice:advice.slice(0,2000),authorizedAction:false};
 });
 }catch(e){if(e.message==="invalid_response")return {status:"invalid_response"};return {status:"unavailable",error:"provider_error"}}
}
