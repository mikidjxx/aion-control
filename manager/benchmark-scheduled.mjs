import {benchmarkFixtures} from "./benchmark-fixtures.mjs";
import {ensureBenchmarkMemory,recordBenchmark} from "./benchmark-memory.mjs";
// Providers must already be wrapped by the production quota/accounting layer.
export async function scheduledBenchmark({db,providers,slot,left,now=Date.now}){
 if(!Number.isSafeInteger(slot)||slot<0||slot%12!==0)return {status:"benchmark_not_due"};
 const candidates=providers.filter(p=>p.enabled===true&&p.zeroCostVerified===true&&typeof p.complete==="function"&&Number.isFinite(left[p.id.split(":")[0]])&&left[p.id.split(":")[0]]>=0.5);
 if(!candidates.length)return {status:"benchmark_no_capacity"};
 await ensureBenchmarkMemory(db);
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_benchmark_slots(slot INTEGER PRIMARY KEY)").run();
 const claim=await db.prepare("INSERT OR IGNORE INTO ai_benchmark_slots(slot) VALUES(?)").bind(slot).run();
 if(claim.meta?.changes!==1)return {status:"benchmark_duplicate"};
 const p=candidates[Math.floor(slot/12)%candidates.length],f=benchmarkFixtures[Math.floor(Math.floor(slot/12)/candidates.length)%benchmarkFixtures.length];
 const start=now();
 try{
  const answer=await p.complete({role:"Return only the requested JSON answer.",input:f.prompt,signal:AbortSignal.timeout(15000),maxTokens:128});
  await recordBenchmark(db,{id:"scheduled:"+slot,provider:p.id.split(":")[0],model:p.id,fixture:f.id,answer,latencyMs:Math.max(0,now()-start),observedAt:now()});
  return {status:"benchmark_recorded"};
 }catch{return {status:"benchmark_failed"};}
}
