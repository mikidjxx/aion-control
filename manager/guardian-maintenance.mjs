// Only deterministic database maintenance; never replay work or modify code.
export async function maintain(db,now=Date.now()){
 const abandoned=await db.prepare("UPDATE bridge_cycles SET status='abandoned' WHERE status='running' AND created<?").bind(now-900000).run();
 const escalated=await db.prepare("UPDATE guardian_incidents SET status='escalated' WHERE status='pending' AND created<?").bind(now-3600000).run();
 return {abandoned:abandoned.meta?.changes??0,escalated:escalated.meta?.changes??0,replayed:0};
}
