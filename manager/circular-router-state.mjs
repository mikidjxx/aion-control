import {selectCircularProvider,completeCircularProvider} from "./circular-provider-router.mjs";
export const CIRCULAR_ROUTER_SCHEMA="CREATE TABLE IF NOT EXISTS ai_circular_routes(scope TEXT PRIMARY KEY,last TEXT,failed INTEGER NOT NULL DEFAULT 0,pending INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL DEFAULT 0,claim TEXT)";
export async function claimCircularRoute(db,scope,providers,claim,now=Date.now()){
 await db.prepare("INSERT OR IGNORE INTO ai_circular_routes(scope) VALUES(?)").bind(scope).run();
 const row=await db.prepare("SELECT * FROM ai_circular_routes WHERE scope=?").bind(scope).first();
 if(!row||row.claim)return null;
 const id=selectCircularProvider(providers,{last:row.last,failed:!!row.failed,pending:!!row.pending,nextAt:row.next_at},now);
 if(id==null)return null;
 const result=await db.prepare("UPDATE ai_circular_routes SET claim=?,last=? WHERE scope=? AND claim IS NULL AND pending=0 AND next_at<=? AND last IS ? AND failed=? AND next_at=?").bind(claim,id,scope,now,row.last,row.failed,row.next_at).run();
 return result.meta?.changes===1?id:null;
}
export async function finishCircularRoute(db,scope,claim,id,outcome,now=Date.now()){
 const state=completeCircularProvider(id,outcome,now);
 const result=await db.prepare("UPDATE ai_circular_routes SET last=?,failed=?,pending=?,next_at=?,claim=CASE WHEN ?=1 THEN claim ELSE NULL END WHERE scope=? AND claim=? AND last=?").bind(id,+state.failed,+state.pending,state.nextAt,+state.pending,scope,claim,id).run();
 return result.meta?.changes===1;
}
// Claims deliberately survive interruptions. Reconcile against the actual job ledger
// before releasing an uncertain claim; never blindly resubmit a potentially billed job.

export async function readCircularRoute(db,scope){
 return await db.prepare("SELECT scope,last,failed,pending,next_at,claim FROM ai_circular_routes WHERE scope=?").bind(scope).first();
}
// Only call after the adapter has established a terminal outcome or confirmed no submission.
export async function reconcileCircularRoute(db,scope,claim,id,outcome,now=Date.now()){
 if(outcome!=="success"&&outcome!=="failure")throw Error("terminal_outcome_required");
 return finishCircularRoute(db,scope,claim,id,outcome,now);
}
