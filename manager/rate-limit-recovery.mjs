// Explicit operator-approved, single-use recovery for the keyless free engine
// left disabled after a historical HTTP 429. Never lift billing stops or live cooldowns.
const recoverable=new Set(["blockrun"]);
export async function recoverRateLimitedEngines(env,configured,now=Date.now()){
 const db=env.AION_DB||env.DB;
 if(!db||env.AION_PAUSED==="true"||env.AION_D1_ROUTING!=="yes"||env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return 0;
 const names=[...new Set(configured.filter(p=>p.enabled===true&&p.zeroCostVerified===true).map(p=>p.id.split(":")[0]))]
  .filter(n=>(recoverable.has(n)||n==="ovhcloud"&&env.AION_PUBLIC_MODEL_RETEST==="true")&&env["AION_"+n.toUpperCase()+"_ZERO_SPEND"]==="confirmed");
 if(!names.length)return 0;
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_rate_limit_recovery(provider TEXT PRIMARY KEY,applied INTEGER NOT NULL DEFAULT 0)").run();
 let count=0;
 for(const name of names){
  const result=await db.batch([
   db.prepare(`INSERT OR IGNORE INTO ai_rate_limit_recovery(provider)
    SELECT i.provider FROM ai_infrastructure i
    WHERE i.provider=? AND i.enabled=0 AND i.zero_cost_verified=1
    AND i.status IN ('disabled','diagnostic_failed','verification_required','rate_limit','cooldown')
    AND (i.last_error IN ('http_429','rate_limit','HTTP 429','Provider unavailable: 429')
      OR (i.last_error IS NULL AND EXISTS(SELECT 1 FROM ai_provider_diagnostics d WHERE d.provider=i.provider AND d.status='failed' AND (d.error LIKE 'Provider unavailable: 429%' OR d.error LIKE 'HTTP 429%'))))
    AND COALESCE(julianday(i.last_check_at), (SELECT julianday(d.attempted_at) FROM ai_provider_diagnostics d WHERE d.provider=i.provider),1e20)<=julianday(?,'-3 hours')
    AND NOT EXISTS(SELECT 1 FROM ai_provider_backoff b WHERE b.provider=i.provider AND b.cooldown_until>?)
    AND EXISTS(SELECT 1 FROM ai_provider_limits l WHERE l.provider=i.provider AND l.reviewed=1 AND length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0)`)
    .bind(name,new Date(now).toISOString(),now),
   db.prepare("UPDATE ai_infrastructure SET enabled=1,status='diagnostic_pending' WHERE provider=? AND enabled=0 AND zero_cost_verified=1 AND EXISTS(SELECT 1 FROM ai_rate_limit_recovery r WHERE r.provider=ai_infrastructure.provider AND r.applied=0)").bind(name),
   db.prepare("UPDATE ai_rate_limit_recovery SET applied=1 WHERE provider=? AND applied=0").bind(name)
  ]);
  count+=result[1]?.meta?.changes??0;
 }
 return count;
}

