// A cron cycle cannot keep a five-minute research slot indefinitely.
const staleMs=15*60000;
export async function recoverInterruptedRuns(db,now=Date.now()){
 const cutoff=new Date(now-staleMs).toISOString(),detected=new Date(now).toISOString();
 const result=await db.prepare(`UPDATE agent_runs SET status='interrupted',finished_at=?
 WHERE status='running' AND finished_at IS NULL AND started_at<? AND
 (id LIKE 'cron-%' OR id LIKE 'fleet-window-%' OR id LIKE 'pool:%' OR id LIKE 'cf-gpu:%')`).bind(detected,cutoff).run();
 return result.meta.changes??0;
}
