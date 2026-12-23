const statuses=["started","draft_ready","incomplete","failed"];
export async function createObserver(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS observer_events (id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL)").run();
 return {async record({jobId,status}){
 if(typeof jobId!=="string"||!jobId.trim()||jobId.length>128||!statuses.includes(status))throw Error("Invalid event");
 await db.prepare("INSERT INTO observer_events(job_id,status,created) VALUES(?,?,?)").bind(jobId,status,Date.now()).run();
 },async summary(){
 const r=await db.prepare("SELECT status, COUNT(*) AS count FROM observer_events GROUP BY status").all();
 return {events:r.results,paymentVerification:"not_connected"};
 }};
}
