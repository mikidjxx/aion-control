import {roleScores} from "./team-eval.mjs";
export async function benchmarkDashboard(db){
 const roles=await roleScores(db);
 const exists=await db.prepare("SELECT 1 n FROM sqlite_master WHERE type='table' AND name=?").bind("ai_benchmark_observations").first();
 const individual=exists?(await db.prepare("SELECT provider,model,dimension,COUNT(*) samples,AVG(score) mean_score,AVG(latency_ms) mean_latency_ms,AVG(tokens) mean_tokens,COUNT(tokens) token_samples,MAX(observed_at) last_observed FROM (SELECT * FROM ai_benchmark_observations ORDER BY observed_at DESC,id DESC LIMIT 1000) GROUP BY provider,model,dimension ORDER BY provider,model,dimension").all()).results??[]:[];
 return {roles,individual,windowLimit:1000};
}
