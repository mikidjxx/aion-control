import {route} from "./router.mjs";
import {resilient} from "./resilience.mjs";
import {reason} from "./reasoning.mjs";
export function createNexus(providers,{maxCalls=60}={}){
 if(!Number.isSafeInteger(maxCalls)||maxCalls<0)throw Error("Invalid budget");
 let remaining=maxCalls;const history=[];const registry=new Map();
 for(const p of providers){
 if(!p.enabled||p.zeroCostVerified!==true||typeof p.complete!=="function"||registry.has(p.id))continue;
 const wrapped=resilient(p);
 registry.set(p.id,{...wrapped,async complete(args){
 if(remaining<=0)throw Error("Session budget exhausted");remaining--;
 const start=Date.now();let success=false;
 try{const r=await wrapped.complete(args);success=true;return r;}
 finally{history.push({provider:p.id,capability:"analysis",success,latencyMs:Date.now()-start});if(history.length>1000)history.shift();}
 }});
 }
 return {async dispatch(task,{publicDataReviewed=false}={}){
 if(!publicDataReviewed)return {status:"needs_data_review"};
 const ranked=route([...registry.values()].map(p=>({...p,cooldownUntil:p.health().cooldownUntil})),{capability:"analysis"},history);
 if(ranked.length<2||remaining<4)return {status:"queued",reason:"Insufficient reviewed providers or budget"};
 return reason(task,ranked,{maxCalls:Math.min(remaining,6)});
 },status(){return {remaining,providers:[...registry.values()].map(p=>p.health()),history:[...history]};}};
}
