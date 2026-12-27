import {syncTursoArchive,tursoSnapshot} from "../../manager/turso-archive.mjs";
import {readFocus} from "../../src/focus.mjs";
import {nearLimit} from "../../src/usage-meter.mjs";
// The authenticated operator can run only the synthetic check, never arbitrary SQL or a forced upload.
// The same shared hourly reservation applies. Paid requests have already passed the Worker budget gate.
export const TURSO_PATH="/api/turso/diagnostic";
export async function tursoDiagnosticRequest({env,request},{now=Date.now(),fetcher=fetch}={}){
 const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
 if(request.method!=="POST")return reply({error:"Method not allowed"},405);
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 if(!env.DB)return reply({error:"Database unavailable"},503);
 try{
  if(env.AION_PAUSED==="true"||await readFocus(env.DB)==="paused")return reply({status:"paused"},409);
  if(env.AION_CLOUDFLARE_PLAN!=="paid"&&await nearLimit(env.DB,now))return reply({status:"budget_guard_paused"},503);
  const result=await syncTursoArchive(env,{now,fetcher,diagnosticOnly:true});
  return reply({...result,archive:await tursoSnapshot(env,now)});
 }catch{return reply({status:"unavailable"},503)}
}
