import {nextAgent} from "../../manager/core.mjs";
import {initialize,record,history,recommend} from "../../manager/memory.mjs";
export async function onRequest({request,env}){
 const json=(x,status=200)=>Response.json(x,{status,headers:{"Cache-Control":"no-store"}});
 if(!env.MANAGER_TOKEN || request.headers.get("Authorization")!=="Bearer "+env.MANAGER_TOKEN) return json({error:"Unauthorized"},401);
 if(!env.AION_DB) return json({error:"D1 binding missing"},503);
 try{
 await initialize(env.AION_DB);
 if(request.method==="GET") return json({nextAgent:nextAgent(),history:await history(env.AION_DB)});
 if(request.method!=="POST") return json({error:"Method not allowed"},405);
 const raw=await request.text(); if(raw.length>65536)return json({error:"Payload too large"},413);
 const data=JSON.parse(raw);
 if(data.event){await record(env.AION_DB,data.event);return json({accepted:true});}
 if(Array.isArray(data.jobs)&&data.jobs.length<=100)return json({jobs:await recommend(env.AION_DB,data.jobs)});
 return json({error:"Invalid payload"},400);
 }catch{return json({error:"Manager request failed"},400);}
}
