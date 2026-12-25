import {isScout,scoutKey,scoutCredentialState} from "./scout-providers.mjs";
import {keyless} from "./cloud-providers.mjs";
import {probeOpenRouter} from "./openrouter-quota-probe.mjs";
export async function observeQuota(env,time,probe=probeOpenRouter){
 const db=env.DB;
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_quota_observations(provider TEXT PRIMARY KEY,checked_at TEXT NOT NULL,status TEXT NOT NULL,used INTEGER,daily_limit INTEGER,remaining INTEGER)").run();
 const now=new Date(time).toISOString();
 const batch=[];
 const providers=await db.prepare("SELECT i.provider,i.infrastructure_type,o.status AS observed_status,o.checked_at FROM ai_infrastructure i LEFT JOIN ai_quota_observations o USING(provider) WHERE i.provider<>'openrouter'").all();
 for(const p of providers.results||[]){
 const name=p.provider;
 const key=env["AION_"+name.toUpperCase()+"_KEY"]||env[name.toUpperCase()+"_API_KEY"];
 const status=name==="aisense"?"public_no_account":isScout(name)?(scoutKey(env,name)?"account_quota_unverified":scoutCredentialState(env,name).keyPresent?"free_confirmation_required":"credentials_missing"):name==="cloudflare"?(env.AION_CLOUDFLARE_PLAN==="paid"?"billing_guard_paused":env.AI?"account_quota_unverified":"binding_missing"):p.infrastructure_type==="local"? (env["AION_"+name.toUpperCase()+"_HOST"]?.fetch?"host_unverified":"host_missing"):name==="ai_horde"?"network_quota_unverified":key||keyless.includes(name)?"account_quota_unverified":"credentials_missing";
 if(p.observed_status===status&&time-Date.parse(p.checked_at)<3600000)continue;
 batch.push(db.prepare("INSERT INTO ai_quota_observations(provider,checked_at,status) VALUES(?,?,?) ON CONFLICT(provider) DO UPDATE SET checked_at=excluded.checked_at,status=excluded.status,used=NULL,daily_limit=NULL,remaining=NULL WHERE excluded.checked_at>=ai_quota_observations.checked_at").bind(name,now,status));
 }
 if(batch.length)await db.batch(batch);
 const old=await db.prepare("SELECT checked_at FROM ai_quota_observations WHERE provider='openrouter'").first();
 if(old&&time-Date.parse(old.checked_at)<300000)return;
 const base=await db.prepare("SELECT used FROM provider_quota WHERE provider='openrouter' AND day=?").bind(now.slice(0,10)).first();
 const q=await probe(env);
 await db.batch([db.prepare("INSERT INTO ai_quota_observations(provider,checked_at,status,used,daily_limit,remaining) VALUES('openrouter',?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET checked_at=excluded.checked_at,status=excluded.status,used=excluded.used,daily_limit=excluded.daily_limit,remaining=excluded.remaining WHERE excluded.checked_at>=ai_quota_observations.checked_at").bind(now,q.status,q.used??null,q.limit??null,q.remaining??null),
 db.prepare("INSERT INTO ai_observation_base VALUES('openrouter',?,?) ON CONFLICT(provider) DO UPDATE SET checked_at=excluded.checked_at,local_used=excluded.local_used WHERE excluded.checked_at>ai_observation_base.checked_at").bind(now,base?.used??0)]);
}

