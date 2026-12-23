import {createProductionBridge} from "../../manager/production-bridge.mjs";
export async function onRequestGet({request,env}){
 if(!env.MANAGER_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.MANAGER_TOKEN)return new Response("Unauthorized",{status:401});
 if(!env.AION_DB)return new Response("Storage unavailable",{status:503});
 const bridge=await createProductionBridge({db:env.AION_DB,providers:[]});
 return Response.json(await bridge.status(),{headers:{"Cache-Control":"no-store"}});
}
