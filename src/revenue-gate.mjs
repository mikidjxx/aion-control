// Fail closed: listings and model output cannot authorize execution.
export function eligibility(task,policy){
 const reasons=[];
 if(!policy||policy.verifiedByOwner!==true||policy.automationAllowed!==true)reasons.push("platform permission not verified");
 if(task?.platform!==policy?.platform)reasons.push("platform mismatch");
 if(task?.upfrontCostMinor!==0)reasons.push("cost unknown or nonzero");
 if(!Number.isSafeInteger(task?.rewardMinor)||task.rewardMinor<=0)reasons.push("reward not established");
 if(!task?.id||!task?.currency)reasons.push("missing task identity");
 if(task?.requiresHumanIdentity!==false)reasons.push("human participation requirement unresolved");
 return {eligible:reasons.length===0,reasons};
}
export function settlementCandidate(task,receipt){
 return {status:"pending_independent_verification",taskId:task?.id??null,reference:receipt?.transactionHash??null,credited:false};
}
