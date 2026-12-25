import {saveMinimum} from "../../src/opportunity-value.mjs";
// Same access as the dashboard. A request can only choose one of the listed minimums.
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export async function onRequestPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 let x;
 try{const raw=await request.text();if(raw.length<=200)x=JSON.parse(raw);}catch{}
 try{return reply(await saveMinimum(env.DB,x?.kind,x?.eur));}
 catch(e){return e?.message==="Invalid minimum"?reply({error:"Invalid minimum"},400):reply({error:"Minimum not saved"},503);}
}
