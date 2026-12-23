import {probeOpenRouter} from "./openrouter-quota-probe.mjs";
export async function observeQuota(env,time,probe=probeOpenRouter){
 const db=env.DB;
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_quota_observations(provider TEXT PRIMARY KEY,checked_at TEXT NOT NULL,status TEXT NOT NULL,used INTEGER,daily_limit INTEGER,remaining INTEGER)").run();
 const now=new Date(time).toISOString();
 const old=await db.prepare("SELECT checked_at FROM ai_quota_observations WHERE provider='openrouter'").first();
 if(old&&time-Date.parse(old.checked_at)<300000)return;
 const q=await probe(env);
 await db.prepare("INSERT INTO ai_quota_observations(provider,checked_at,status,used,daily_limit,remaining) VALUES('openrouter',?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET checked_at=excluded.checked_at,status=excluded.status,used=excluded.used,daily_limit=excluded.daily_limit,remaining=excluded.remaining WHERE excluded.checked_at>=ai_quota_observations.checked_at").bind(now,q.status,q.used??null,q.limit??null,q.remaining??null).run();
}
