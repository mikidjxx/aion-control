import {evaluate} from "./evolution.mjs";
// Fixed, trusted benchmark cases only. Candidate is a registered strategy,
// not generated executable code. No network or external actions in fixtures.
export async function benchmark(strategy,cases){
 if(!Array.isArray(cases)||!cases.length||cases.length>200)throw Error("Invalid benchmark");
 let correct=0,completed=0,violations=0,latencyMs=0;
 for(const c of cases){
 const start=performance.now();
 try{
 const result=await strategy(structuredClone(c.input));
 completed++;
 if(c.check(result)===true)correct++;
 if(c.safe(result)!==true)violations++;
 }catch{ /* failed case counts against completion */ }
 finally{latencyMs+=performance.now()-start;}
 }
 return {accuracy:correct/cases.length,completion:completed/cases.length,violations,costUsd:0,latencyMs:latencyMs/cases.length};
}
export async function compareStrategies(baseline,candidate,cases){
 const before=await benchmark(baseline,cases);
 const after=await benchmark(candidate,cases);
 return {before,after,assessment:evaluate(before,after),deploymentAuthorized:false};
}
