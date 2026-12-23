export async function infrastructureSnapshot(db){
 const safe=async sql=>{try{return (await db.prepare(sql).all()).results||[]}catch{return null}};
 const [registry,observations,knowledge,limits,usage]=await Promise.all([
 safe("SELECT provider,infrastructure_type,enabled,priority,status,zero_cost_verified,successful_calls,failed_calls FROM ai_infrastructure ORDER BY priority,provider"),
 safe("SELECT * FROM ai_quota_observations"),safe("SELECT * FROM ai_integration_knowledge"),
 safe("SELECT provider,daily_limit,minute_limit,reviewed FROM ai_provider_limits"),
 safe("SELECT provider,used,minute_used FROM provider_quota WHERE day=date('now')")]);
 return {registry,observations,knowledge,limits,usage};
}
