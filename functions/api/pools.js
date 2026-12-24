import {discardPool} from "../../src/pool-finder.mjs";
// Mirko can take a pool off the list, or put it back. Nothing is deleted and nothing is sent to the pool.
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export async function onRequestPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 let x;
 try{const raw=await request.text();if(raw.length<=600)x=JSON.parse(raw);}catch{}
 if(typeof x?.url!=="string"||typeof x.discarded!=="boolean")return reply({error:"Invalid request"},400);
 try{return await discardPool(env.DB,x.url,x.discarded)?reply({url:x.url,discarded:x.discarded}):reply({error:"Pool not found"},404);}
 catch{return reply({error:"Choice not saved"},503);}
}
