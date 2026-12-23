import {inspect,correction} from "./guardian.mjs";
export async function createGuardianRuntime(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS guardian_incidents (id TEXT PRIMARY KEY, agent TEXT NOT NULL, kind TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'open', created INTEGER NOT NULL)").run();
 return {async ingest(event,{hostVerified=false}={}){
 if(!hostVerified)throw Error("Trusted telemetry required");
 const plan=inspect([event])[0];if(!plan)return {status:"ignored"};
 await db.prepare("INSERT OR IGNORE INTO guardian_incidents(id,agent,kind,created) VALUES(?,?,?,?)").bind(event.id,event.agent,event.kind,Date.now()).run();
 return {status:"recorded",plan};
 },async request(id,{hostVerified=false}={}){
 if(!hostVerified)return {status:"review_required"};
 const row=await db.prepare("SELECT * FROM guardian_incidents WHERE id=?").bind(id).first();
 if(!row||row.status!=="open")return {status:"unavailable"};
 const plan=inspect([{id:row.id,agent:row.agent,kind:row.kind}])[0];
 const result=correction(plan,{attempts:row.attempts,hostVerified:true});
 if(result.status==="escalate"){await db.prepare("UPDATE guardian_incidents SET status='escalated' WHERE id=? AND status='open'").bind(id).run();return result;}
 const changed=await db.prepare("UPDATE guardian_incidents SET attempts=attempts+1,status='pending' WHERE id=? AND status='open' AND attempts=?").bind(id,row.attempts).run();
 return changed.meta?.changes===1?{...result,incidentId:id}:{status:"conflict"};
 },async resolve(id,success,{hostVerified=false}={}){
 if(!hostVerified||typeof success!=="boolean")throw Error("Reviewed result required");
 await db.prepare("UPDATE guardian_incidents SET status=? WHERE id=? AND status='pending'").bind(success?"resolved":"open",id).run();
 },async summary(){const r=await db.prepare("SELECT status,COUNT(*) n FROM guardian_incidents GROUP BY status").all();return r.results;}
 };
}
