export async function createQuota(db,{dailyLimit,now=Date.now}={}){
 if(!Number.isSafeInteger(dailyLimit)||dailyLimit<1||dailyLimit>10000)throw Error("Invalid quota");
 await db.prepare("CREATE TABLE IF NOT EXISTS global_quota (day TEXT PRIMARY KEY, used INTEGER NOT NULL)").run();
 return {async reserve(){
 const day=new Date(now()).toISOString().slice(0,10);
 const r=await db.prepare("INSERT INTO global_quota(day,used) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET used=used+1 WHERE used<?").bind(day,dailyLimit).run();
 return r.meta?.changes===1;
 },wrap(provider){const quota=this;return {...provider,async complete(args){if(!await quota.reserve())throw Error("Global daily quota exhausted");return provider.complete(args);}};}};
}
// Counts attempted calls, including failures. No claim of monetary cost control.
