import {rankSources} from "./learning.mjs";
import {planTask} from "./task-planner.mjs";
import {executeTask} from "./task-executor.mjs";
export function decide({sources=[],history=[],task=null,policy=null,paused=false}={}){
 if(paused)return {action:"idle",reason:"kill_switch"};
 if(task&&policy){const plan=planTask(task,policy);if(plan.status==="planned")return {action:"prepare_local",plan};}
 return {action:"research",sources:rankSources(sources,history),reason:"collect_evidence"};
}
export function runLocal(task,policy,{paused=false}={}){
 if(paused)return {status:"blocked",reason:"kill_switch"};
 return executeTask(task,policy);
}
export function reflect(runs=[]){
 const recent=runs.slice(0,100);
 return {observations:recent.length,completed:recent.filter(r=>r.status==="research_complete").length,failed:recent.filter(r=>r.status==="failed").length,verifiedRevenue:null,externalWrites:false};
}
