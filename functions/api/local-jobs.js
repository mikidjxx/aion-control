import {answerJob,claimJob,localSnapshot} from "../../src/browser-engines.mjs";
// Same access as the dashboard. A request can only take a page to read or answer one it has taken.
const headers={"Cache-Control":"no-store"};
const allowed=(env,request)=>!!env.AION_VIEW_TOKEN&&request?.headers.get("Authorization")==="Bearer "+env.AION_VIEW_TOKEN;
const reply=(body,status=200)=>Response.json(body,{status,headers});
export async function onRequestGet({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 return reply(await localSnapshot(env.DB));
}
export async function onRequestPost({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 let x;try{const raw=await request.text();if(raw.length<=20000)x=JSON.parse(raw)}catch{}
 try{
  if(x?.action==="claim")return reply(await claimJob(env,x));
  if(x?.action==="answer")return reply(await answerJob(env,x));
  return reply({error:"Invalid request"},400);
 }catch(e){
  if(e?.message==="Invalid engine")return reply({error:"Invalid engine"},400);
  if(e?.message==="Unknown job")return reply({error:"Unknown job"},409);
  return reply({error:"Job not saved"},503);
 }
}
