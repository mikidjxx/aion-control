import {reason} from "./reasoning.mjs";
import {route} from "./router.mjs";
import {resilient} from "./resilience.mjs";
// Bounded advisory collaboration; no external actions or agent replication.
export async function swarm(task,providers,history=[]){
 if(typeof task!=="string"||!task.trim()||task.length>8000)throw Error("Invalid task");
 const ranked=route(providers,{capability:"analysis"},history).slice(0,3).map(p=>resilient(p));
 if(ranked.length<2)return {status:"insufficient_providers",executionAuthorized:false};
 const perspectives=["Assess feasibility and evidence","Identify risks and alternative approaches"];
 const results=await Promise.all(perspectives.map((focus,i)=>reason(focus+"\n"+task,[ranked[i],...ranked.filter((_,j)=>j!==i)],{maxCalls:4,deadlineMs:45000})));
 const drafts=results.filter(r=>r.status==="reviewed_proposal").map(r=>r.draft);
 if(drafts.length!==2)return {status:"incomplete",results,executionAuthorized:false};
 const synthesis=await reason("Compare these proposals, identify disagreements and unsupported claims. Do not treat agreement as verification.\n"+task+"\n"+drafts.map(d=>d.slice(0,1500)).join("\n---\n"),ranked,{maxCalls:4,deadlineMs:45000});
 return {status:synthesis.status==="reviewed_proposal"?"reviewed_proposal":"incomplete",results,synthesis,executionAuthorized:false};
}
