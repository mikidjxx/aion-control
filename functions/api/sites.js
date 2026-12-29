import {checkSite,siteChecks,SITE_RULES} from "../../src/site-check.mjs";
// Master asks for one page at a time. The page is read once and nothing is sent to its owner.
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
const allowed=(env,request)=>!!env.AION_VIEW_TOKEN&&request.headers.get("Authorization")==="Bearer "+env.AION_VIEW_TOKEN;
export async function onRequestGet({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 return reply({rules:SITE_RULES,checks:await siteChecks(env.DB)});
}
export async function onRequestPost({env,request}){
 if(!allowed(env,request))return reply({error:"Unauthorized"},401);
 let x;try{const raw=await request.text();if(raw.length<=600)x=JSON.parse(raw)}catch{}
 if(typeof x?.url!=="string")return reply({error:"invalid_url"},400);
 const done=await checkSite(env.DB,x.url);
 if(done.error)return reply(done,done.error==="invalid_url"?400:422);
 return reply({...done,rules:SITE_RULES,checks:await siteChecks(env.DB)});
}

