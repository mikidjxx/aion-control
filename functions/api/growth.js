import {cachedProjection} from "../../src/secondary-db.mjs";
import {growthSnapshot} from "../../src/growth.mjs";
// Read-only growth history. Aggregates only: no summaries, titles or credentials.
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return new Response("Unauthorized",{status:401,headers});
 if(!env.DB)return Response.json({error:"Database unavailable"},{status:503,headers});
 try{
  const result=await cachedProjection(env,"growth-v1",()=>growthSnapshot(env.DB),{ttlMs:300000,staleMs:3600000});
  return Response.json(result.value,{headers:{...headers,"X-AION-DB-Source":result.source,"X-AION-Data-Stale":String(result.stale)}});
 }
 catch{return Response.json({error:"Growth history unavailable"},{status:503,headers});}
}
