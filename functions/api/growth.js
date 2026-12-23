import {growthSnapshot} from "../../src/growth.mjs";
// Read-only growth history. Aggregates only: no summaries, titles or credentials.
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return new Response("Unauthorized",{status:401,headers});
 if(!env.DB)return Response.json({error:"Database unavailable"},{status:503,headers});
 try{return Response.json(await growthSnapshot(env.DB),{headers});}
 catch{return Response.json({error:"Growth history unavailable"},{status:503,headers});}
}
