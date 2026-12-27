import {isResearchService} from "./research-services.mjs";
// Declarative integration catalog. No execution of discovered code or credentials.
export const integrationRoutes=Object.freeze({
 cloud:{adapter:"manager/routes.mjs",quota:"manager/provider-quota.mjs",observer:"manager/quota-observer.mjs"},
 local:{adapter:"manager/local-provider.mjs",quota:"manager/provider-quota.mjs",observer:"manager/quota-observer.mjs"},
 service:{adapter:"manager/aisense-tools.mjs",quota:"manager/provider-quota.mjs",observer:"src/provider-diagnostics.mjs"},
 distributed:{adapter:"src/public-reasoner.mjs",quota:"manager/provider-quota.mjs",observer:"manager/quota-observer.mjs"}
});
export async function syncIntegrationKnowledge(db,time=Date.now()){
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_integration_knowledge(provider TEXT PRIMARY KEY,adapter_path TEXT NOT NULL,quota_path TEXT NOT NULL,observer_path TEXT NOT NULL,next_step TEXT NOT NULL,updated_at TEXT NOT NULL)").run();
 const rows=await db.prepare("SELECT i.provider,i.infrastructure_type,i.status,k.adapter_path,k.quota_path,k.observer_path,k.next_step FROM ai_infrastructure i LEFT JOIN ai_integration_knowledge k USING(provider)").all();
 const batch=[];
 for(const p of rows.results||[]){
 const route=isResearchService(p.provider)?{...integrationRoutes.service,adapter:"manager/research-services.mjs"}:integrationRoutes[p.provider==="ai_horde"?"distributed":p.infrastructure_type];
 if(!route)continue;
 const next=p.status==="adapter_review"?"verify_adapter_and_credentials":p.status==="credentials_required"?"verify_documentation_and_credentials":p.infrastructure_type==="local"?"verify_host_and_capacity":"verify_account_quota_and_adapter";
 if(p.adapter_path===route.adapter&&p.quota_path===route.quota&&p.observer_path===route.observer&&p.next_step===next)continue;
 batch.push(db.prepare("INSERT INTO ai_integration_knowledge VALUES(?,?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET adapter_path=excluded.adapter_path,quota_path=excluded.quota_path,observer_path=excluded.observer_path,next_step=excluded.next_step,updated_at=excluded.updated_at WHERE adapter_path<>excluded.adapter_path OR next_step<>excluded.next_step OR quota_path<>excluded.quota_path OR observer_path<>excluded.observer_path").bind(p.provider,route.adapter,route.quota,route.observer,next,new Date(time).toISOString()));
 }
 if(batch.length)await db.batch(batch);
}

