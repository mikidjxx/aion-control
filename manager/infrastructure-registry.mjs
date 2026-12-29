import {syncContracts} from "./provider-contracts.mjs";
import {scoutNames,scoutKey} from "./scout-providers.mjs";
import {researchNames,researchKey} from "./research-services.mjs";
import {ensureAccounting} from "./accounting.mjs";
const cloud=["cloudflare","openrouter","groq","gemini","cerebras","sambanova","huggingface","together","deepinfra","fireworks","mistral","zai","ovhcloud","requesty","sealion","kilo","inferaft","blockrun","ai_horde"];
const local=["ollama","llamacpp","vllm","lmstudio","localai","sglang"];
// Idempotent rollout for existing D1 databases, never changes operator decisions.
export async function ensureScoutRegistry(db){
 const rows=scoutNames.map(name=>[name,"cloud","verification_required",0,0]);
 rows.push(...researchNames.map(name=>[name,"service","verification_required",0,0]));
 rows.push(["aisense","service","verification_required",1,1]);
 for(let i=0;i<rows.length;i+=20){const part=rows.slice(i,i+20);await db.prepare("INSERT OR IGNORE INTO ai_infrastructure(provider,infrastructure_type,status,enabled,zero_cost_verified) VALUES "+part.map(()=>"(?,?,?,?,?)").join(",")).bind(...part.flat()).run()}
}
export async function ensureInfrastructure(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_infrastructure(provider TEXT PRIMARY KEY,infrastructure_type TEXT NOT NULL,enabled INTEGER DEFAULT 0,priority INTEGER DEFAULT 5,status TEXT DEFAULT 'pending',zero_cost_verified INTEGER DEFAULT 0,successful_calls INTEGER DEFAULT 0,failed_calls INTEGER DEFAULT 0,last_check_at TEXT,last_error TEXT)").run();
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_provider_limits(provider TEXT PRIMARY KEY REFERENCES ai_infrastructure(provider),daily_limit INTEGER NOT NULL CHECK(daily_limit>0),minute_limit INTEGER NOT NULL CHECK(minute_limit>0 AND minute_limit<=daily_limit),reviewed INTEGER NOT NULL DEFAULT 0 CHECK(reviewed IN (0,1)),evidence_ref TEXT NOT NULL,reviewed_at TEXT NOT NULL)").run();
 await db.prepare("CREATE TABLE IF NOT EXISTS provider_quota(provider TEXT NOT NULL,day TEXT NOT NULL,used INTEGER NOT NULL,minute INTEGER NOT NULL,minute_used INTEGER NOT NULL,PRIMARY KEY(provider,day))").run();
 await ensureAccounting(db);
 const rows=[...cloud,...local].map(name=>[name,local.includes(name)?"local":name==="ai_horde"?"distributed":"cloud",local.includes(name)?"host_required":"verification_required"]);
 for(let i=0;i<rows.length;i+=30){const part=rows.slice(i,i+30);await db.prepare("INSERT OR IGNORE INTO ai_infrastructure(provider,infrastructure_type,status) VALUES "+part.map(()=>"(?,?,?)").join(",")).bind(...part.flat()).run();}
 // Public, unauthenticated, no payment channel; never re-enable a manually disabled row.
 await ensureScoutRegistry(db);
}
export async function reviewedLimits(db,name){
 return db.prepare("SELECT l.daily_limit,l.minute_limit FROM ai_provider_limits l JOIN ai_infrastructure i ON i.provider=l.provider WHERE l.provider=? AND l.reviewed=1 AND i.enabled=1 AND i.zero_cost_verified=1").bind(name).first();
}
export async function recordProvider(db,name,ok,error=null){
 await db.prepare("UPDATE ai_infrastructure SET successful_calls=successful_calls+?,failed_calls=failed_calls+?,last_check_at=?,last_error=? WHERE provider=?").bind(ok?1:0,ok?0:1,new Date().toISOString(),ok?null:String(error||"provider_error").slice(0,80),name).run();
}


 // Enroll only virgin rows for accounts explicitly attested free-only. A manually stopped or previously tested row stays stopped.
// Recovery is limited to explicitly attested free routes awaiting verification; suspended and errored rows stay excluded.
const enrollableCloud=new Set(["groq","openrouter","zai","requesty","sealion","inferaft","kilo","ovhcloud","blockrun"]);
export async function activateAttestedScouts(env,configured=[]){
 const db=env.AION_DB||env.DB;
 if(!db||env.AION_PAUSED==="true"||env.AION_D1_ROUTING!=="yes"||env.AION_GLOBAL_QUOTA_REVIEWED!=="yes")return 0;
 const permitted=n=>enrollableCloud.has(n)&&(!["ovhcloud","blockrun"].includes(n)||env.AION_PUBLIC_MODEL_RETEST==="true");
 const candidates=[...scoutNames.filter(n=>!!scoutKey(env,n)),...researchNames.filter(n=>!!researchKey(env,n)),...configured.filter(p=>p.enabled===true&&p.zeroCostVerified===true&&permitted(p.id.split(":")[0])).map(p=>p.id.split(":")[0]).filter(n=>env["AION_"+n.toUpperCase()+"_ZERO_SPEND"]==="confirmed")];
 const names=[...new Set(candidates)];
 if(!names.length)return 0;
 await ensureScoutRegistry(db);
 await syncContracts(db);
 const r=await db.prepare(`UPDATE ai_infrastructure SET enabled=1,zero_cost_verified=1,status='diagnostic_pending'
 WHERE provider IN (${names.map(()=>"?").join(",")}) AND status='verification_required' AND enabled=0 AND zero_cost_verified=0
 AND successful_calls=0 AND failed_calls=0 AND last_check_at IS NULL
 AND NOT EXISTS(SELECT 1 FROM ai_provider_diagnostics d WHERE d.provider=ai_infrastructure.provider)
 AND EXISTS(SELECT 1 FROM ai_provider_limits l WHERE l.provider=ai_infrastructure.provider AND l.reviewed=1 AND length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0)`).bind(...names).run();
 const recoveryNames=names.filter(n=>permitted(n)&&!["ovhcloud","blockrun"].includes(n)&&env['AION_'+n.toUpperCase()+'_ZERO_SPEND']==='confirmed');
 if(!recoveryNames.length)return r.meta?.changes??0;
 const recovered=await db.prepare(`UPDATE ai_infrastructure SET enabled=1,status='diagnostic_pending' WHERE provider IN (${recoveryNames.map(()=>'?').join(',')}) AND enabled=0 AND zero_cost_verified=1 AND status='verification_required' AND last_error IS NULL AND EXISTS(SELECT 1 FROM ai_provider_limits l WHERE l.provider=ai_infrastructure.provider AND l.reviewed=1 AND length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0)`).bind(...recoveryNames).run();
 return (r.meta?.changes??0)+(recovered.meta?.changes??0);
}

