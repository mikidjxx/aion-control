const topics=["ai_grants","open_source_grants","sponsorship","cloud_credits","api_services","digital_products","authorized_blockchain_rewards","partnerships","revenue_models","cost_optimization"];
export const fundingRoles=topics.map((focus,i)=>({id:"energy:funding:"+i,focus}));
export function assessFunding(records,now=Date.now()){
 if(!Array.isArray(records)||records.length>1000)throw Error("Invalid records");
 return records.filter(r=>topics.includes(r.focus)&&r.eligibilityReviewed===true&&r.termsReviewed===true&&r.authorized===true&&r.upfrontCost===0&&typeof r.source==="string"&&r.source.startsWith("https://")&&Number.isFinite(r.checkedAt)&&r.checkedAt<=now&&now-r.checkedAt<=86400000).map(r=>({id:r.id,focus:r.focus,source:r.source,status:"candidate",applicationAuthorized:false,spendingAuthorized:false}));
}
export function fundingBudget({verifiedReceiptMicros,committedCostMicros}){
 if(![verifiedReceiptMicros,committedCostMicros].every(v=>Number.isSafeInteger(v)&&v>=0))throw Error("Invalid ledger totals");
 return {verifiedReceiptMicros,committedCostMicros,unallocatedMicros:Math.max(0,verifiedReceiptMicros-committedCostMicros),automaticSpending:false};
}
