// Shared circuit breaker across Worker instances. State lives in ai_provider_backoff, the same table
// accounting.mjs already updates: no extra D1 write for an isolated failure, one row only when the breaker trips.
// Without a database, or if the read fails, it behaves as before: in memory only.
export function resilient(provider,{threshold=3,cooldownMs=300000,now=Date.now,db=null}={}){
 let failures=0,until=0,busy=false;
 const name=provider.id.split(":")[0];
 // The longer of the local cooldown and the one another instance wrote.
 async function cooling(){
  if(now()<until)return true;
  if(!db)return false;
  try{
   const row=await db.prepare("SELECT cooldown_until FROM ai_provider_backoff WHERE provider=?").bind(name).first();
   return Number(row?.cooldown_until??0)>now();
  }catch{return false}
 }
 async function rest(ms,reason){
  until=now()+ms;
  if(!db)return;
  try{await db.prepare("INSERT INTO ai_provider_backoff(provider,cooldown_until,reason) VALUES(?,?,?) ON CONFLICT(provider) DO UPDATE SET cooldown_until=MAX(cooldown_until,excluded.cooldown_until),reason=CASE WHEN reason='rate_limit' AND cooldown_until>? THEN reason ELSE excluded.reason END").bind(name,now()+ms,reason,now()).run();}catch{}
 }
 return {...provider,async complete(args){
 if(busy||await cooling())throw Error("Provider cooling down or busy");
 busy=true;
 try{const r=await provider.complete(args);failures=0;until=0;return r;}
 catch(e){
  const msg=String(e?.message||"");
  if(++failures>=threshold){
   const rate=/(?:HTTP |Provider unavailable: )429$/.test(msg);
   const retry=Number.isSafeInteger(e?.retryAfterMs)&&e.retryAfterMs>0?e.retryAfterMs:0;
   await rest(rate?Math.max(15*60000,retry):Math.max(cooldownMs,retry),rate?"rate_limit":retry>cooldownMs?"temporary_error":"repeated_failures");
   failures=0;
  }
  throw e;
 }
 finally{busy=false;}
 },health(){return {id:provider.id,busy,cooldownUntil:until,failures};}};
}
