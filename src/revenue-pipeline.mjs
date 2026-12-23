import {executeTask} from "./task-executor.mjs";
export function prepareRevenueTask(task,policy){
 if(!task||!policy)return {status:"blocked",reason:"missing_task_or_policy"};
 const result=executeTask(task,policy);
 if(result.status!=="review_required")return result;
 return {status:"prepared",taskId:task.id,output:result.output,rewardOfferedMinor:task.rewardMinor,currency:task.currency,submissionStatus:"not_submitted",settlementStatus:"unverified",credited:false};
}
export function rankCandidates(tasks=[]){
 return tasks.filter(t=>t.upfrontCostMinor===0&&Number.isSafeInteger(t.rewardMinor)&&t.rewardMinor>0&&Number.isFinite(t.estimatedSeconds)&&t.estimatedSeconds>0).sort((a,b)=>String(a.currency).localeCompare(String(b.currency))||(b.rewardMinor/b.estimatedSeconds-a.rewardMinor/a.estimatedSeconds));
}
