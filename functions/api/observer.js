import {createObserver} from "../../manager/observer.mjs";
export async function onRequestGet({request,env}){
 if(!env.MANAGER_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.MANAGER_TOKEN)return new Response("Unauthorized",{status:401});
 if(!env.AION_DB)return new Response("Database unavailable",{status:503});
 const observer=await createObserver(env.AION_DB);
 return Response.json(await observer.summary(),{headers:{"Cache-Control":"no-store"}});
}
