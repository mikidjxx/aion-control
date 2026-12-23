import {authorize} from "./sentinel.mjs";
import {createCortex} from "./cortex.mjs";
export function createExecutor(providers,{observer,maxCalls=60}={}){
 const cortex=createCortex(providers,{maxCalls});let busy=false;
 return {async run(job){
 if(busy)return {status:"busy"};
 if(!authorize(job).allowed)return {status:"rejected"};
 if(!observer||typeof observer.record!=="function")throw Error("Telemetry required");
 busy=true;
 try{
 await observer.record({jobId:job.id,status:"started"});
 const result=await cortex.run([job]);
 const status=result.result?.status==="reviewed_proposal"?"draft_ready":"incomplete";
 await observer.record({jobId:job.id,status});
 return {status,result,submitted:false,paymentVerified:false};
 }catch(e){await observer.record({jobId:job.id,status:"failed"});throw e;}
 finally{busy=false;}
 }};
}
