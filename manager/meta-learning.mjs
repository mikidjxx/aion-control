import {evaluate} from "./evolution.mjs";
// Compare strategies on independently reviewed fixtures; no model weight updates.
export function compareLearning({baseline,candidate,fixtureReviewed=false,sampleCount}){
 if(!fixtureReviewed||!Number.isSafeInteger(sampleCount)||sampleCount<30)return {status:"insufficient_evidence"};
 return {status:"evaluated",assessment:evaluate(baseline,candidate),sampleCount,automaticDeployment:false};
}
