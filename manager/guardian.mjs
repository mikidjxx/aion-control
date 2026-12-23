const checks=["heartbeat","queue_stall","provider_failure","duplicate_work","invalid_output","missing_evidence","quota_exhaustion","latency","memory_conflict","permission_violation"];
const fixes=["retry_bounded","requeue","provider_review","deduplicate","validate_output","request_evidence","pause_quota","reduce_concurrency","quarantine_memory","pause_permission"];
export const guardianRoles=[...checks.map((focus,i)=>({id:"guardian:detect:"+i,focus})),...fixes.map((focus,i)=>({id:"guardian:repair:"+i,focus}))];
export function inspect(events){
 if(!Array.isArray(events)||events.length>1000)throw Error("Invalid batch");
 return events.filter(e=>checks.includes(e.kind)&&typeof e.agent==="string"&&typeof e.id==="string").map(e=>({eventId:e.id,agent:e.agent,detector:"guardian:detect:"+checks.indexOf(e.kind),repairer:"guardian:repair:"+checks.indexOf(e.kind),action:fixes[checks.indexOf(e.kind)],status:"proposed"}));
}
export function correction(plan,{attempts=0,hostVerified=false}={}){
 if(!hostVerified||!fixes.includes(plan.action)||!Number.isInteger(attempts)||attempts<0)return {status:"review_required"};
 if(attempts>=2)return {status:"escalate"};
 if(["pause_quota","pause_permission","quarantine_memory"].includes(plan.action))return {status:"containment_requested",action:plan.action};
 return {status:"repair_requested",action:plan.action,attempt:attempts+1};
}
// Requests only: host must enforce permissions, persistence and idempotency.
