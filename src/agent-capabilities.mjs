const capabilities=Object.freeze({
 "Crypto Work":["json_validation","text_summary","public_data_extraction"],
 "Node & Network":["public_endpoint_check","json_validation"],
 "Dust & Rewards":["owned_wallet_readonly","public_data_extraction"],
 "Test & Earn":["public_endpoint_check","json_validation"],
 "Survey Agent":["machine_survey"]
});
export function authorize(agent,task,policy){
 if(!capabilities[agent]?.includes(task?.kind))return {allowed:false,reason:"unsupported"};
 if(!policy||policy.verifiedByOwner!==true||policy.automationAllowed!==true||policy.platform!==task.platform||task.upfrontCostMinor!==0||task.requiresHumanIdentity!==false)return {allowed:false,reason:"policy"};
 if(task.kind==="machine_survey"&&(policy.aiSurveyAllowed!==true||task.requiresPersonalExperience!==false))return {allowed:false,reason:"survey_requires_human"};
 if(task.kind==="owned_wallet_readonly"&&task.ownershipConfirmed!==true)return {allowed:false,reason:"ownership"};
 return {allowed:true,externalWrites:false};
}
export function answerMachineSurvey(questions,evidence){
 if(!Array.isArray(questions)||questions.length>50||!evidence||typeof evidence!=="object")return {status:"blocked"};
 const answers=[];
 for(const q of questions){
 if(!q||typeof q.id!=="string"||q.kind!=="factual"||!Object.hasOwn(evidence,q.id))return {status:"needs_evidence",submitted:false};
 const answer=evidence[q.id];
 if(typeof answer!=="string"||answer.length>2000||(Array.isArray(q.options)&&!q.options.includes(answer)))return {status:"invalid_answer",submitted:false};
 answers.push({id:q.id,answer});
 }
 return {status:"prepared",answers,submitted:false,paid:false};
}
export {capabilities};
