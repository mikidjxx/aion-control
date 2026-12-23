import {inventory,account} from "./accounting.mjs";
// Explicit reviewed limits only; atomic reservations shared across runtimes.
export async function reserveProvider(env,provider,now=Date.now()){
 const name=provider.toLowerCase(), prefix="AION_"+name.toUpperCase();
 const db=env.AION_DB||env.DB;
 if(!db)return false;
 const registry=env.AION_D1_ROUTING==="yes";
 const limits=registry?(await inventory(db,now)).find(p=>p.provider===name&&p.eligible):null;
 if(registry&&!limits)return false;
 const daily=Number(registry?limits.cap:env[prefix+"_DAILY_LIMIT"]), minute=Number(registry?limits.minute_limit:env[prefix+"_MINUTE_LIMIT"]);
 if((!registry&&env[prefix+"_QUOTA_REVIEWED"]!=="yes")||!Number.isSafeInteger(daily)||daily<1||daily>100000||!Number.isSafeInteger(minute)||minute<1||(!registry&&minute>daily))return false;
 const day=new Date(now).toISOString().slice(0,10), slot=Math.floor(now/60000);
 if(!registry)await db.prepare("CREATE TABLE IF NOT EXISTS provider_quota (provider TEXT NOT NULL, day TEXT NOT NULL, used INTEGER NOT NULL, minute INTEGER NOT NULL, minute_used INTEGER NOT NULL, PRIMARY KEY(provider,day))").run();
 const r=await db.prepare("INSERT INTO provider_quota(provider,day,used,minute,minute_used) VALUES(?,?,1,?,1) ON CONFLICT(provider,day) DO UPDATE SET used=used+1,minute=excluded.minute,minute_used=CASE WHEN minute=excluded.minute THEN minute_used+1 ELSE 1 END WHERE used<? AND (minute<excluded.minute OR (minute=excluded.minute AND minute_used<?))").bind(name,day,slot,daily,minute).run();
 return r.meta?.changes===1;
}
export function wrapProvider(env,p){
 return {...p,async complete(args){
  const prefix=p.id.split(":")[0],name=prefix==="edge"?"cloudflare":prefix;
  if(!await reserveProvider(env,name))throw Error("Provider quota unavailable");
  return account(env,name,measure=>p.complete({...args,measure}));
 }};
}
