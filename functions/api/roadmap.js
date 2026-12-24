import {roadmap} from "../../src/roadmap.mjs";
import {systemFacts} from "../../src/system-facts.mjs";
import {reviewsSnapshot} from "../../src/system-review.mjs";
// Read-only: the thirty priorities with their measured state, the shared skills, the plan and the consumption.
export async function onRequestGet({env,request}){
 const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 if(!env.DB)return reply({error:"Database unavailable"},503);
 try{
  const facts=await systemFacts(env.DB),reviews=await reviewsSnapshot(env.DB,facts);
  return reply({asOf:new Date().toISOString(),points:roadmap(facts,reviews),skills:facts.skills,plan:facts.plan,usage:facts.usage,reviews});
 }catch{return reply({error:"Roadmap unavailable"},503)}
}
