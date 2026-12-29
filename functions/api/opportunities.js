import {chooseOpportunity} from "../../src/opportunity-eligibility.mjs";
// Master takes an opportunity waiting for a person off the list, or puts it back. Nothing is deleted or sent.
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export async function onRequestPost({env,request}){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 let x;
 try{const raw=await request.text();if(raw.length<=600)x=JSON.parse(raw);}catch{}
 if(typeof x?.id!=="string"||![null,"discarded"].includes(x.choice))return reply({error:"Invalid request"},400);
 try{return await chooseOpportunity(env.DB,x.id,x.choice)?reply({id:x.id,choice:x.choice}):reply({error:"Opportunity not found"},404);}
 catch{return reply({error:"Choice not saved"},503);}
}

