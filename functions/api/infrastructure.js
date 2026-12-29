import {stagedServiceInventory} from "../../src/staged-service-inventory.mjs";
import {computeConfiguration} from "../../src/external-compute.mjs";
import {tursoSnapshot} from "../../manager/turso-archive.mjs";
import {isScout,scoutProviders,scoutCatalog} from "../../manager/scout-providers.mjs";
import {isResearchService,researchServices,researchCredentialState} from "../../manager/research-services.mjs";
import {readiness} from "../../manager/routes.mjs";
import {inventory,cloudflareNeuronSnapshot} from "../../manager/accounting.mjs";
import {recentTeamRuns} from "../../manager/team-plan.mjs";
import {memorySnapshot} from "../../manager/shared-memory.mjs";
import {roleScores,teamComparison} from "../../manager/team-eval.mjs";
// Read-only inventory. Never returns credentials or activates providers.
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 const reply=(body,status=200)=>Response.json(body,{status,headers});
 if(!env.AION_VIEW_TOKEN || request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN) return reply({error:"Unauthorized"},401);
 const db=env.AION_DB||env.DB;
 if(!db)return reply({error:"Database unavailable"},503);
 try{
 const providers=await inventory(db);
 const diagnostics=(await db.prepare("SELECT provider,status,model,attempted_at,finished_at,answer,error FROM ai_provider_diagnostics").all()).results;
 const byProvider=new Map(diagnostics.map(r=>[r.provider,r]));
 for(const p of providers){
  p.diagnostic=byProvider.get(p.provider)||null;
  if(p.provider==="ai_horde")p.infrastructure_type="distributed";
  const key="AION_"+p.provider.toUpperCase();
  p.configuration=p.provider==="cloudflare"?"AI · AION_CF_FREE_VERIFIED (GPU) / AION_EDGE_MODEL · AION_EDGE_ZERO_SPEND (manager)":p.provider==="ai_horde"?"AION_HORDE_ENABLED · AION_HORDE_MODEL":key+(p.infrastructure_type==="local"?"_HOST":"_KEY")+" · "+key+"_MODEL · "+key+"_ZERO_SPEND · "+key+"_COMPATIBILITY";
  if(["openrouter","groq","gemini","zai","requesty","sealion","inferaft"].includes(p.provider))p.configuration=p.provider.toUpperCase()+"_API_KEY · "+key+"_FREE_VERIFIED (pool) / "+key+"_KEY · "+key+"_MODEL · "+key+"_ZERO_SPEND (manager)";
  if(isScout(p.provider))p.configuration="AION_SCOUT_KEYS oppure "+key+"_KEY + "+key+"_ZERO_SPEND · modello fisso: "+scoutProviders[p.provider].model+" · verifica D1";
  if(isResearchService(p.provider)){const s=researchCredentialState(env,p.provider);p.configuration=(s.credentialNames.length?s.credentialNames.join(" oppure ")+" + ":"Senza chiave · ")+s.confirmationName+" · "+researchServices[p.provider].model+" · verifica D1";}
  if(p.provider==="aisense")p.configuration="Senza conto · UUID pubblico · test automatico";
  if(["ovhcloud","kilo","blockrun"].includes(p.provider))p.configuration="Senza chiave · "+key+"_FREE_VERIFIED (pool) / "+key+"_MODEL · "+key+"_ZERO_SPEND (manager)";
 }
 const week=await db.prepare(`SELECT day,SUM(ok) ok,SUM(failed) failed,SUM(tokens) tokens,SUM(measured) measured
 FROM ai_daily_usage WHERE day BETWEEN date('now','-6 days') AND date('now') GROUP BY day ORDER BY day DESC`).all();
 const team=await recentTeamRuns(db),teamwork={scores:await roleScores(db),comparison:await teamComparison(db)};
 const resolved=readiness(env,providers);
 return reply({stagedServices:stagedServiceInventory(env,resolved.providers??providers),cloudflareNeurons:await cloudflareNeuronSnapshot(db),compute:computeConfiguration(env),team,teamwork,memory:await memorySnapshot(db),archive:await tursoSnapshot(env),week:week.results,...resolved,scoutCatalog:scoutCatalog(env,providers),asOf:new Date().toISOString(),catalogued:providers.length,eligible:providers.filter(p=>p.eligible).length,providers,verification:"Eligibility is configuration evidence, not live inference verification."});
 }catch{return reply({error:"Infrastructure inventory unavailable"},503);}
}

