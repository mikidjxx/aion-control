import {benchmarkFixtures,evaluateFixture} from "./benchmark-fixtures.mjs";
export async function ensureBenchmarkMemory(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS ai_benchmark_observations (id TEXT PRIMARY KEY, provider TEXT NOT NULL, model TEXT NOT NULL, fixture TEXT NOT NULL, dimension TEXT NOT NULL, score INTEGER NOT NULL, latency_ms INTEGER NOT NULL, tokens INTEGER, observed_at INTEGER NOT NULL)").run();
 await db.prepare("CREATE INDEX IF NOT EXISTS ai_benchmark_lookup ON ai_benchmark_observations(provider,model,observed_at)").run();
}
export async function recordBenchmark(db,{id,provider,model,fixture,answer,latencyMs,tokens=null,observedAt=Date.now()}){
 const valid=s=>typeof s==="string"&&s.length>0&&s.length<=200;
 const f=benchmarkFixtures.find(x=>x.id===fixture),score=evaluateFixture(fixture,answer);
 if(![id,provider,model].every(valid)||!f||score===null||!Number.isSafeInteger(latencyMs)||latencyMs<0||!Number.isSafeInteger(observedAt)||observedAt<0||(tokens!==null&&(!Number.isSafeInteger(tokens)||tokens<0)))throw Error("invalid benchmark observation");
 return db.prepare("INSERT INTO ai_benchmark_observations(id,provider,model,fixture,dimension,score,latency_ms,tokens,observed_at) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING").bind(id,provider,model,fixture,f.dimension,score,latencyMs,tokens,observedAt).run();
}
export async function recentBenchmarks(db,provider,model){
 const r=await db.prepare("SELECT fixture,dimension,score,latency_ms,tokens,observed_at FROM ai_benchmark_observations WHERE provider=? AND model=? ORDER BY observed_at DESC,id DESC LIMIT 100").bind(provider,model).all();
 return r.results??[];
}
