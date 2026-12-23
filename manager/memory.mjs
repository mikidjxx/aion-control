import {agents,rankJobs,verifiedRevenue} from "./core.mjs";
// D1 binding required. Store only sanitized public metadata, never credentials.
export async function initialize(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS agent_events (id TEXT PRIMARY KEY, agent TEXT NOT NULL, jobId TEXT NOT NULL, source TEXT NOT NULL, status TEXT NOT NULL, created INTEGER NOT NULL)").run();
}
export async function record(db,e){
 if(!agents.includes(e.agent)||!["found","in_progress","submitted","rejected"].includes(e.status)) throw Error("Invalid event");
 for(const k of ["id","jobId","source"]) if(typeof e[k]!=="string"||!e[k]||e[k].length>200) throw Error("Invalid field");
 await db.prepare("INSERT OR IGNORE INTO agent_events VALUES (?,?,?,?,?,?)").bind(e.id,e.agent,e.jobId,e.source,e.status,Date.now()).run();
}
export async function history(db){
 const r=await db.prepare("SELECT * FROM agent_events ORDER BY created DESC LIMIT 1000").all();
 return r.results;
}
export async function recommend(db,jobs){return rankJobs(jobs,await history(db));}
