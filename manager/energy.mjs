const physical=["solar","wind","storage","heat_recovery","electrical_efficiency","tariffs","energy_communities","metering","incentives","sustainability"];
const compute=["cpu","gpu","free_cloud","free_api","efficient_models","local_inference","authorized_distributed_compute","token_efficiency","memory_efficiency","scheduling"];
export const energyRoles=[...physical.map((focus,i)=>({id:"energy:physical:"+i,focus})),...compute.map((focus,i)=>({id:"energy:compute:"+i,focus}))];
export function assessResources(records){
 return records.filter(r=>r.authorized===true&&r.termsReviewed===true&&r.hardZeroSpend===true&&r.evidenceReviewed===true&&Number.isFinite(r.capacity)&&r.capacity>0&&typeof r.unit==="string"&&typeof r.source==="string"&&r.source.startsWith("https://")).map(r=>({id:r.id,capacity:r.capacity,unit:r.unit,source:r.source,status:"candidate",activationAuthorized:false}));
}
export function energyBudget({watts,hours,eurPerKwh}){
 if(![watts,hours,eurPerKwh].every(v=>Number.isFinite(v)&&v>=0))throw Error("Invalid measurements");
 const kWh=watts*hours/1000;return {kWh,costEUR:kWh*eurPerKwh};
}
// Advisory only; no access to third-party compute, utility controls or purchases.
