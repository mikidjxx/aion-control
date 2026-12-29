// Opt-in prototype; not wired into production until every ZeroGPU caller shares it.
export const ZERO_GPU_SCHEMA = "CREATE TABLE IF NOT EXISTS zerogpu_reservations (id TEXT PRIMARY KEY, seconds INTEGER NOT NULL, seconds_reset INTEGER NOT NULL, runs_reset INTEGER NOT NULL, created_at INTEGER NOT NULL)";
export async function reserveZeroGPU(db,{id,seconds,quota,observedAt,now=Date.now()}){
 if(typeof id!=="string"||!id||id.length>200||!Number.isSafeInteger(seconds)||seconds<=0||!Number.isSafeInteger(observedAt)||observedAt>now||now-observedAt>15000)return false;
 const s=quota?.seconds,r=quota?.turns;
 const valid=q=>Number.isSafeInteger(q?.left)&&Number.isSafeInteger(q?.of)&&q.of>0&&q.left>=0&&q.left<=q.of&&Number.isFinite(Date.parse(q.back))&&Date.parse(q.back)>now;
 if(!valid(s)||!valid(r))return false;
 const sr=Date.parse(s.back),rr=Date.parse(r.back);
 await db.prepare(ZERO_GPU_SCHEMA).run();
 // Expired reservations no longer protect either quota window.
 await db.prepare("DELETE FROM zerogpu_reservations WHERE seconds_reset<=? AND runs_reset<=?").bind(now,now).run();
 // Retain ambiguous reservations until their respective windows expire.
 // Count all outstanding reservations conservatively, even if reflected in provider counters.
 const result=await db.prepare("INSERT OR IGNORE INTO zerogpu_reservations(id,seconds,seconds_reset,runs_reset,created_at) SELECT ?,?,?,?,? WHERE ? + COALESCE((SELECT SUM(seconds) FROM zerogpu_reservations WHERE seconds_reset>?),0)<=? AND 1+(SELECT COUNT(*) FROM zerogpu_reservations WHERE runs_reset>?)<=?")
 .bind(id,seconds,sr,rr,now,seconds,now,s.left-Math.ceil(s.of*.05),now,r.left-Math.ceil(r.of*.05)).run();
 return result.meta?.changes===1;
}
