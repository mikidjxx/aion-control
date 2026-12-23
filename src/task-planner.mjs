import {eligibility} from "./revenue-gate.mjs";
const supported=new Set(["text_summary","json_validation","public_data_extraction","text_statistics","json_canonicalization","line_deduplication"]);
export function planTask(task,policy){
 const gate=eligibility(task,policy);
 if(!gate.eligible)return {status:"blocked",reason:"policy_gate"};
 if(!supported.has(task.kind))return {status:"blocked",reason:"unsupported_task"};
 if(typeof task.input!=="string"||task.input.length>20000)return {status:"blocked",reason:"invalid_input"};
 return {status:"planned",taskId:task.id,kind:task.kind,steps:["validate_input","execute_local","validate_output","review_submission"],externalWrites:false,maxAttempts:1};
}
