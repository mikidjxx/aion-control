// Media adapters with their own queue/ledger still share a provider-local circuit.
export const MEDIA_FAILURE_LIMIT=3, MEDIA_REST_MS=5*60000;
export const MEDIA_HEALTH_SCHEMA="CREATE TABLE IF NOT EXISTS studio_provider_streaks(provider TEXT PRIMARY KEY,failures INTEGER NOT NULL,updated_at INTEGER NOT NULL)";
export async function mediaCooldown(db,provider){
 return (await db.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider=?").bind(provider).first())?.until_at??0;
}
export async function mediaFailure(db,provider,now,explicitRest=0,streakRest=MEDIA_REST_MS){
 const delay=Number.isFinite(explicitRest)&&explicitRest>0?explicitRest:0;
 await db.batch([
  db.prepare("INSERT INTO studio_provider_streaks VALUES(?,1,?) ON CONFLICT(provider) DO UPDATE SET failures=failures+1,updated_at=excluded.updated_at").bind(provider,now),
  db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) SELECT provider,updated_at+MAX(?,?) FROM studio_provider_streaks WHERE provider=? AND failures>=? ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind(Math.max(MEDIA_REST_MS,Number.isFinite(streakRest)?streakRest:0),delay,provider,MEDIA_FAILURE_LIMIT),
  ...(delay?[db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind(provider,now+delay)]:[])
 ]);
 return mediaCooldown(db,provider);
}
export async function mediaSuccess(db,provider){
 // Do not remove an externally imposed cooldown, including a concurrent refusal.
 await db.prepare("DELETE FROM studio_provider_streaks WHERE provider=?").bind(provider).run();
}
export async function mediaRestrict(db,provider,until){
 await db.prepare("INSERT INTO studio_provider_cooldowns(provider,until_at) VALUES(?,?) ON CONFLICT(provider) DO UPDATE SET until_at=MAX(until_at,excluded.until_at)").bind(provider,until).run();
}
