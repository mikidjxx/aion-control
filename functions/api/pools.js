import {CHOICE_REASONS,choosePool} from "../../src/pool-finder.mjs";
// Master marks a pool as done or discarded, or puts it back. Nothing is deleted and nothing is sent to the pool.
// "Done" says that Master made the request, not that a payment arrived.
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export async function onRequestPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 let x;
 try{const raw=await request.text();if(raw.length<=600)x=JSON.parse(raw);}catch{}
 const choice=x?.choice??null,reason=x?.reason??null;
 if(typeof x?.url!=="string"||!("choice" in x)||![null,"done","discarded"].includes(choice)||reason!==null&&(choice!=="discarded"||!CHOICE_REASONS.includes(reason)))return reply({error:"Invalid request"},400);
 try{return await choosePool(env.DB,x.url,choice,reason)?reply({url:x.url,choice,reason}):reply({error:"Pool not found"},404);}
 catch{return reply({error:"Choice not saved"},503);}
}

