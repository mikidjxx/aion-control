import {focusState,poolsOn,saveFocus} from "../../src/focus.mjs";
// Same access as the dashboard. The only thing a request can change is which listed task is active.
const headers={"Cache-Control":"no-store"};
const allowed=(env,request)=>!!env.AION_VIEW_TOKEN&&request?.headers.get("Authorization")==="Bearer "+env.AION_VIEW_TOKEN;
const reply=(body,status=200)=>Response.json(body,{status,headers});
export async function onRequestGet({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 return reply(await focusState(env.DB));
}
export async function onRequestPost({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 let focus;
 try{const raw=await request.text();if(raw.length<=200)focus=JSON.parse(raw)?.focus;}catch{}
 if(focus==="pools"&&!poolsOn(env))return reply({error:"Pool search is off"},409);
 try{return reply(await saveFocus(env.DB,focus));}
 catch(e){return e?.message==="Invalid focus"?reply({error:"Invalid focus"},400):reply({error:"Focus not saved"},503);}
}
