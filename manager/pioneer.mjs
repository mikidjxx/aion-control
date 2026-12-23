import {evaluate} from "./evolution.mjs";
// Discovery records are untrusted. Only operator-owned registry and benchmark
// adapters may establish evidence. Never install code or provision credentials.
export async function assessCandidate(candidate,{approvedAdapters,verify,benchmark,baseline}){
 if(!candidate||!approvedAdapters.includes(candidate.adapter)||typeof candidate.model!=="string"||!candidate.model.trim())return {status:"manual_review"};
 const evidence=await verify(candidate);
 if(!evidence||evidence.licenseAllowed!==true||evidence.hardZeroSpend!==true||evidence.dataPolicyAllowed!==true||evidence.endpointApproved!==true)return {status:"rejected"};
 const metrics=await benchmark(candidate);
 const assessment=evaluate(baseline,metrics);
 if(!assessment.eligible)return {status:"rejected",assessment};
 return {status:"eligible_for_registry",configuration:{adapter:candidate.adapter,model:candidate.model},assessment,codeExecutionAuthorized:false};
}
// Eligibility is not registration: persistence and activation must be wired by a trusted host.
