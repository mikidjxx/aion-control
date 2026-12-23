import {decide} from "./brain.mjs";
export function autonomousPlan({sources=[],history=[],paused=false,slot=0}={}){
 const decision=decide({sources,history,paused});
 if(decision.action==="idle")return decision;
 const ranked=decision.sources??[];
 // Preserve exploration without requiring an external model.
 const exploration=ranked.length?ranked[((slot%ranked.length)+ranked.length)%ranked.length]:null;
 const selected=[...new Set([...ranked.slice(0,2),exploration].filter(Boolean))];
 return {action:"research",sources:selected,reason:"local_adaptive_policy",externalWrites:false,maxSources:3};
}
export function nextStep(results=[]){
 const available=results.filter(r=>r.data!==undefined&&r.data!==null);
 return {action:available.length?"review_evidence":"retry_next_cycle",available:available.length,paid:false,externalWrites:false};
}
