// Advisory-only policy gate. No model output can grant execution authority.
export function authorize(job){
 if(!job||job.authorized!==true||job.automationAllowed!==true||job.cost!==0||job.publicDataReviewed!==true)return {allowed:false,reason:"missing reviewed authorization"};
 if(job.kind!=="public_analysis")return {allowed:false,reason:"unsupported action"};
 return {allowed:true,scope:"advisory_only"};
}
