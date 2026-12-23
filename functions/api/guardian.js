import {createGuardianRuntime} from "../../manager/guardian-runtime.mjs";
export async function onRequestGet({request,env}){
 if(!env.MANAGER_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.MANAGER_TOKEN)return new Response("Unauthorized",{status:401});
 if(!env.AION_DB)return new Response("Storage unavailable",{status:503});
 const guardian=await createGuardianRuntime(env.AION_DB);
 return Response.json({incidents:await guardian.summary(),mode:"reviewed_remediation_requests",automaticRepair:false},{headers:{"Cache-Control":"no-store"}});
}
