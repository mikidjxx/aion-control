import {createNexus} from "./nexus.mjs";
import {rankJobs} from "./core.mjs";
import {authorize} from "./sentinel.mjs";
export function createCortex(providers,options={}){
 const nexus=createNexus(providers,options);
 return {async run(jobs,history=[]){
 const eligible=rankJobs(jobs,history).filter(j=>authorize(j).allowed&&typeof j.description==="string"&&j.description.trim()&&j.description.length<=6000);
 if(!eligible.length)return {status:"no_eligible_job"};
 const job=eligible[0];
 const result=await nexus.dispatch("Prepare a factual advisory solution, with uncertainties: "+job.description,{publicDataReviewed:true});
 return {jobId:job.id,result,externalExecutionAuthorized:false};
 },status:()=>nexus.status()};
}
