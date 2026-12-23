import {nextAgent,rankJobs} from "./core.mjs";
import {route} from "./router.mjs";
import {reason} from "./reasoning.mjs";
import {diagnose} from "./evolution.mjs";
import {scout} from "./scout.mjs";
// One advisory cycle; caller supplies trusted configuration and public inputs.
export async function cycle({jobs=[],history=[],providerHistory=[],technologies=[],providers=[],now=Date.now()}={}){
 const agent=nextAgent(now);
 const ranked=rankJobs(jobs,history,now);
 const findings=diagnose(history);
 const candidates=scout(technologies);
 const available=route(providers,{capability:"analysis"},providerHistory);
 const base={agent,findings,candidates,eligibleJobs:ranked.length,executionAuthorized:false};
 if(!ranked.length)return {...base,status:"no_eligible_job"};
 if(available.length<2)return {...base,status:"insufficient_providers"};
 const job=ranked[0];
 // Only explicitly public, sanitized task descriptions may reach providers.
 if(job.publicDataReviewed!==true||typeof job.description!=="string"||job.description.length>6000)return {...base,status:"needs_data_review",jobId:job.id};
 const result=await reason("Prepare an advisory plan for this public authorized task. Verify claims independently before submission. "+job.description,available,{maxCalls:6});
 return {...base,status:result.status,jobId:job.id,result};
}
