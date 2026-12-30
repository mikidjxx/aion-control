import {isScout,scoutProviders} from "./scout-providers.mjs";
import {callsLeft,steady,productionBlock,contracts,contractsChecked} from "./provider-contracts.mjs";
// One row per UTC day and provider. NULL measurements stay unknown.
export async function ensureAccounting(db){
 for(const ddl of [
  "ai_daily_costs(provider TEXT NOT NULL REFERENCES ai_infrastructure(provider),day TEXT NOT NULL,currency TEXT NOT NULL CHECK(currency GLOB '[A-Z][A-Z][A-Z]'),amount_micros INTEGER NOT NULL CHECK(typeof(amount_micros)='integer' AND amount_micros BETWEEN 0 AND 9007199254740991),evidence_ref TEXT NOT NULL CHECK(length(trim(evidence_ref))>0),PRIMARY KEY(provider,day))",
  'ai_daily_usage(provider TEXT,day TEXT,ok INTEGER,failed INTEGER,tokens INTEGER,neurons REAL,measured INTEGER,PRIMARY KEY(provider,day))',
  'ai_observation_base(provider TEXT PRIMARY KEY,checked_at TEXT,local_used INTEGER)',
  'ai_quota_observations(provider TEXT PRIMARY KEY,checked_at TEXT NOT NULL,status TEXT NOT NULL,used INTEGER,daily_limit INTEGER,remaining INTEGER)',
  "ai_provider_diagnostics(provider TEXT PRIMARY KEY,day TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN ('running','deferred','verified','failed')),attempted_at TEXT NOT NULL,finished_at TEXT,model TEXT NOT NULL,answer INTEGER,error TEXT)",
  'ai_provider_backoff(provider TEXT PRIMARY KEY,cooldown_until INTEGER NOT NULL,reason TEXT NOT NULL)',
  'ai_engine_streaks(provider TEXT PRIMARY KEY,failures INTEGER NOT NULL,updated_at INTEGER NOT NULL)',
  'ai_documentation(provider TEXT PRIMARY KEY,version TEXT,protocol TEXT,auth TEXT,quota_hint TEXT,updated_at TEXT)'
 ])await db.prepare("CREATE TABLE IF NOT EXISTS "+ddl).run();
 await db.prepare("CREATE INDEX IF NOT EXISTS ai_usage_day ON ai_daily_usage(day)").run();
 // Shorten only legacy internal failure cooldowns; preserve explicit rate limits.
 await db.prepare("UPDATE ai_provider_backoff SET cooldown_until=MIN(cooldown_until,(SELECT updated_at FROM ai_engine_streaks s WHERE s.provider=ai_provider_backoff.provider)+300000) WHERE reason='repeated_failures' AND EXISTS(SELECT 1 FROM ai_engine_streaks s WHERE s.provider=ai_provider_backoff.provider AND s.failures>=3)").run();
}

// Three consecutive provider failures open a five-minute circuit, scoped to that provider.
// A failed retry opens it again; a useful answer clears the streak.
// A pause that a provider asked for keeps its name, so that nobody lifts it early.
export const REST_AFTER=3,REST_MS=5*60000;
const valid=n=>Number.isSafeInteger(n)&&n>=0;
export const tokensOf=u=>valid(u?.total_tokens)?u.total_tokens:valid(u?.prompt_tokens)&&valid(u?.completion_tokens)?u.prompt_tokens+u.completion_tokens:null;
export const neuronsOf=u=>Number.isFinite(u?.neurons)&&u.neurons>=0?u.neurons:null;
// How long an engine has to be left alone after this error, and why.
export function restAfter(error){
 const msg=String(error?.message||"");
 const delay=Number.isSafeInteger(error?.retryAfterMs)&&error.retryAfterMs>0?error.retryAfterMs:0;
 if(/(?:HTTP |Provider unavailable: )429$/.test(msg))return {backoff:Math.max(15*60000,delay),reason:"rate_limit"};
 if(/(?:HTTP |Provider unavailable: )5[0-9]{2}$/.test(msg)||msg==="timeout")return {backoff:Math.max(5*60000,delay),reason:"temporary_error"};
 return {backoff:0,reason:"provider_error"};
}
// The exact fault, for the dashboard. Only known shapes are kept: a provider's own text never reaches the database.
export function faultOf(error){
 const msg=String(error?.message||""),http=/^(?:HTTP |Provider unavailable: )([1-5][0-9]{2})$/.exec(msg)?.[1];
 return http?"http_"+http:/^[a-z][a-z_]{2,39}$/.test(msg)?msg:"provider_error";
}
// Statements that record the calls of one engine: one call, or all those of a work session together.
// row: failures after the last useful answer, the only ones that can put the engine to rest.
export function usageChanges(db,name,{ok=0,failed=0,tokens=null,neurons=null,measured=Number(tokens!==null),backoff=0,reason=null,fault=reason,row=failed}){
 const now=Date.now(),day=new Date(now).toISOString().slice(0,10);
 const changes=[
  db.prepare(`INSERT INTO ai_daily_usage VALUES(?,?,?,?,?,?,?) ON CONFLICT(provider,day) DO UPDATE SET
   ok=ok+excluded.ok,failed=failed+excluded.failed,measured=measured+excluded.measured,
   tokens=CASE WHEN excluded.tokens IS NULL THEN tokens ELSE COALESCE(tokens,0)+excluded.tokens END,
   neurons=CASE WHEN excluded.neurons IS NULL THEN neurons ELSE COALESCE(neurons,0)+excluded.neurons END`)
   .bind(name,day,ok,failed,tokens,neurons,measured),
  db.prepare("UPDATE ai_infrastructure SET successful_calls=successful_calls+?,failed_calls=failed_calls+?,last_check_at=?,last_error=? WHERE provider=?")
   .bind(ok,failed,new Date(now).toISOString(),row?fault:null,name)
 ];
 if(backoff)changes.push(db.prepare("INSERT INTO ai_provider_backoff VALUES(?,?,?) ON CONFLICT(provider) DO UPDATE SET cooldown_until=MAX(cooldown_until,excluded.cooldown_until),reason=CASE WHEN reason='rate_limit' AND cooldown_until>? THEN reason ELSE excluded.reason END").bind(name,now+backoff,reason,now));
 if(ok)changes.push(db.prepare("DELETE FROM ai_engine_streaks WHERE provider=?").bind(name));
 // Request-size failures are not evidence of provider unavailability.
 if(row&&!["input_too_large","second_model","studio_role_format"].includes(fault))changes.push(
  db.prepare("INSERT INTO ai_engine_streaks VALUES(?,?,?) ON CONFLICT(provider) DO UPDATE SET failures=failures+excluded.failures,updated_at=excluded.updated_at").bind(name,row,now),
  db.prepare(`INSERT INTO ai_provider_backoff SELECT provider,updated_at+${REST_MS},'repeated_failures'
   FROM ai_engine_streaks WHERE provider=? AND failures>=${REST_AFTER}
   ON CONFLICT(provider) DO UPDATE SET cooldown_until=MAX(cooldown_until,excluded.cooldown_until),reason=CASE WHEN reason='rate_limit' AND cooldown_until>? THEN reason ELSE excluded.reason END`).bind(name,now));
 return changes;
}
export async function account(env,name,execute){
 if(env.AION_D1_ROUTING!=="yes")return execute(()=>{});
 const db=env.AION_DB||env.DB,call={ok:0,failed:1,tokens:null,neurons:null,...restAfter(null),fault:"provider_error"};
 try{
  const result=await execute(u=>{call.tokens=tokensOf(u);call.neurons=neuronsOf(u)});
  Object.assign(call,{ok:1,failed:0});
  return result;
 }catch(e){Object.assign(call,restAfter(e),{fault:faultOf(e)});
  if(/^(?:Provider unavailable: |HTTP )402$/.test(e?.message??"")||name==="freeai"&&e?.message==="freeai_unverified_source"){
   await db.prepare("UPDATE ai_infrastructure SET enabled=0,zero_cost_verified=0,status='billing_blocked' WHERE provider=?").bind(name).run();
  }
  throw e}
 finally{await db.batch(usageChanges(db,name,call))}
}

// A snapshot may already include our earlier calls. Deduct only subsequent reservations.
export async function inventory(db,now=Date.now()){
 const iso=new Date(now).toISOString(),day=iso.slice(0,10);
 const sql=`SELECT i.provider,i.infrastructure_type,i.priority,i.enabled,i.status,i.zero_cost_verified,
  i.successful_calls,i.failed_calls,i.last_check_at,i.last_error,l.daily_limit,l.minute_limit,l.reviewed,CASE WHEN length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0 THEN 1 ELSE 0 END has_review,
  COALESCE(q.used,0) used,CASE WHEN q.minute=? THEN q.minute_used ELSE 0 END minute_used,
  o.status observation,o.checked_at,o.used observed_used,o.daily_limit observed_limit,o.remaining observed_remaining,b.local_used,
  COALESCE(a.ok,0) ok,COALESCE(a.failed,0) failed,a.tokens,a.neurons,COALESCE(a.measured,0) measured,
  COALESCE(f.cooldown_until,0) cooldown_until,f.reason cooldown_reason,c.amount_micros,c.currency,k.adapter_path,k.quota_path,k.observer_path,k.next_step,d.protocol,d.version,d.auth,d.quota_hint,diag.status diagnostic_status,diag.model diagnostic_model,diag.day diagnostic_day,diag.attempted_at diagnostic_attempted_at,diag.error diagnostic_error
  FROM ai_infrastructure i LEFT JOIN ai_provider_limits l USING(provider)
  LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=?
  LEFT JOIN ai_provider_backoff f ON f.provider=i.provider
  LEFT JOIN ai_daily_costs c ON c.provider=i.provider AND c.day=?
  LEFT JOIN ai_daily_usage a ON a.provider=i.provider AND a.day=?
  LEFT JOIN ai_quota_observations o ON o.provider=i.provider
  LEFT JOIN ai_observation_base b ON b.provider=i.provider AND b.checked_at=o.checked_at
  LEFT JOIN ai_integration_knowledge k ON k.provider=i.provider
  LEFT JOIN ai_documentation d ON d.provider=i.provider
  LEFT JOIN ai_provider_diagnostics diag ON diag.provider=i.provider ORDER BY i.priority,i.provider`;
 const read=query=>db.prepare(query).bind(Math.floor(now/60000),day,day,day).all();
 const optional={
  ai_integration_knowledge:"NULL adapter_path,NULL quota_path,NULL observer_path,NULL next_step",
  ai_documentation:"NULL protocol,NULL version,NULL auth,NULL quota_hint",
  ai_provider_diagnostics:"NULL status,NULL model,NULL day,NULL attempted_at,NULL error"
 };
 // Preserve every policy and quota join. A missing diagnostic can never verify a scout.
 let query=sql,page;
 for(;;){
  try{page=await read(query);break}catch(error){
   const table=/no such table: (?:main\.)?(\w+)/i.exec(String(error?.message))?.[1];
   if(!Object.hasOwn(optional,table))throw error;
   query=query.replace("LEFT JOIN "+table+" ","LEFT JOIN (SELECT NULL provider,"+optional[table]+") ");
   delete optional[table];
   console.warn("provider_inventory_metadata_unavailable",table);
  }
 }
 const {results}=page;
 return results.map(p=>evaluateQuota(p,now,day,scoutProviders[p.provider]?.drawings));
}

// Keep reservation reads independent of documentation, telemetry and dashboard tables.
export async function quotaState(db,name,now=Date.now()){
 const day=new Date(now).toISOString().slice(0,10);
 const p=await db.prepare(`SELECT i.provider,i.priority,i.enabled,i.zero_cost_verified,i.successful_calls,i.failed_calls,
 l.daily_limit,l.minute_limit,l.reviewed,CASE WHEN length(trim(l.evidence_ref))>0 AND length(trim(l.reviewed_at))>0 THEN 1 ELSE 0 END has_review,
 COALESCE(q.used,0) used,CASE WHEN q.minute=? THEN q.minute_used ELSE 0 END minute_used,
 o.status observation,o.checked_at,o.used observed_used,o.daily_limit observed_limit,o.remaining observed_remaining,b.local_used,
 COALESCE(f.cooldown_until,0) cooldown_until,a.tokens,a.neurons,COALESCE(a.measured,0) measured
 FROM ai_infrastructure i LEFT JOIN ai_provider_limits l USING(provider)
 LEFT JOIN provider_quota q ON q.provider=i.provider AND q.day=?
 LEFT JOIN ai_daily_usage a ON a.provider=i.provider AND a.day=?
 LEFT JOIN ai_quota_observations o ON o.provider=i.provider
 LEFT JOIN ai_observation_base b ON b.provider=i.provider AND b.checked_at=o.checked_at
 LEFT JOIN ai_provider_backoff f ON f.provider=i.provider WHERE i.provider=?`)
 .bind(Math.floor(now/60000),day,day,name).first();
 return p?evaluateQuota(p,now,day):null;
}
// keep: calls set aside for pictures, which the choice of a text engine must not count on.
function evaluateQuota(p,now,day,keep=0){
  const age=now-Date.parse(p.checked_at);
  const fresh=p.observation==="observed"&&age>=0&&age<=600000&&p.checked_at.startsWith(day)&&p.local_used!=null&&p.local_used<=p.used&&
   [p.observed_remaining,p.observed_used,p.observed_limit].every(n=>Number.isSafeInteger(n)&&n>=0)&&p.observed_remaining+p.observed_used===p.observed_limit;
  const reviewed=p.has_review===1&&p.reviewed===1&&Number.isSafeInteger(p.daily_limit)&&p.daily_limit<=100000&&Number.isSafeInteger(p.minute_limit)&&p.minute_limit>0&&p.minute_limit<=p.daily_limit;
  const cap=reviewed?Math.min(p.daily_limit,fresh?p.local_used+p.observed_remaining:Infinity):null;
  const remaining=cap===null?null:Math.min(Math.max(0,cap-p.used),callsLeft(p));
  const policyBlock=productionBlock(p.provider);
  const blocked=(p.provider==="openrouter"&&!fresh)||!!policyBlock;
  const eligible=!!(p.enabled===1&&p.zero_cost_verified===1&&reviewed&&!blocked&&p.cooldown_until<=now&&remaining>keep&&p.minute_used<p.minute_limit);
  const score=eligible?(p.successful_calls+2)/(p.successful_calls+p.failed_calls+4)*remaining/p.daily_limit/(1+Math.max(0,p.priority)/10):0;
  return {...p,daily_unlimited:steady(p.provider),policy_block:policyBlock,contract:contracts[p.provider]??null,contract_checked:contracts[p.provider]?contractsChecked:null,valid_limits:reviewed,cap,fresh,remaining:policyBlock?0:blocked?null:remaining,eligible,score};
}

export async function ranked(db){
 return (await inventory(db)).filter(p=>p.eligible).sort((a,b)=>b.score-a.score||a.provider.localeCompare(b.provider)).map(p=>p.provider);
}


// Local diagnostic only: separate ledgers may overlap and are not account billing telemetry.
export async function cloudflareNeuronSnapshot(db,now=Date.now()){
 const day=new Date(now).toISOString().slice(0,10),limit=9500;
 try{
  const a=await db.prepare("SELECT neurons,ok,failed FROM ai_daily_usage WHERE provider='cloudflare' AND day=?").bind(day).first();
  const s=await db.prepare("SELECT neurons,pictures FROM studio_days WHERE day=?").bind(day).first();
  const readReserved=async table=>{
   try{return (await db.prepare("SELECT used FROM "+table+" WHERE day=?").bind(day).first())?.used??null}catch{return null}
  };
  const textReserved=await readReserved("ai_cf_text_reservations"),studioReserved=await readReserved("studio_neuron_reservations");
  return {day,limit,textReported:a?.neurons??null,studioAccounted:s?.neurons??null,textReserved,studioReserved,textCalls:(a?.ok??0)+(a?.failed??0),pictures:s?.pictures??0,accountVerified:false,scope:"local_ledgers_not_reconciled"};
 }catch{return {day,limit,textReported:null,studioAccounted:null,accountVerified:false,scope:"telemetry_unavailable"}}
}
