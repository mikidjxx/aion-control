// Advisory evolution only. No self-modification, deployment or shell execution.
const metrics=["accuracy","completion","costUsd","latencyMs","violations"];
function valid(m){return m && metrics.every(k=>Number.isFinite(m[k])&&m[k]>=0)&&m.accuracy<=1&&m.completion<=1;}
export function evaluate(baseline,candidate){
 if(!valid(baseline)||!valid(candidate))return {eligible:false,reason:"invalid metrics"};
 if(candidate.violations!==0||candidate.costUsd>baseline.costUsd||candidate.accuracy<baseline.accuracy||candidate.completion<baseline.completion||candidate.latencyMs>baseline.latencyMs)return {eligible:false,reason:"regression or policy violation"};
 const improved=candidate.accuracy>baseline.accuracy||candidate.completion>baseline.completion||candidate.costUsd<baseline.costUsd||candidate.latencyMs<baseline.latencyMs;
 return {eligible:improved,reason:improved?"pareto improvement; human review required":"no improvement"};
}
export function diagnose(events){
 const counts={};for(const e of events){if(!["timeout","rate_limit","rejected","invalid_output","duplicate","unavailable"].includes(e.failure))continue;counts[e.failure]=(counts[e.failure]||0)+1;}
 return Object.entries(counts).sort((a,b)=>b[1]-a[1]).map(([failure,count])=>({failure,count}));
}
export function proposal({id,problem,change,baseline,candidate,evidence}){
 if(!id||!problem||!change||!Array.isArray(evidence)||!evidence.length)throw Error("Missing proposal evidence");
 return {id,problem,change,evidence,assessment:evaluate(baseline,candidate),state:"pending_review",deploymentAuthorized:false};
}
