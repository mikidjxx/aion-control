// Pure policy: callers persist state and enforce verified quota, cooldown and admission.
export const PROVIDER_INTERVAL_MS=60000;
export const nextCircleAt=now=>now+PROVIDER_INTERVAL_MS;
export function selectCircularProvider(providers,state={},now=Date.now()){
 if(now<(state.nextAt??0)||state.pending)return null;
 const ids=[...new Set(providers.map(p=>p.id))];
 const index=ids.indexOf(state.last);
 const start=index<0?0:(index+(state.failed?1:0))%ids.length;
 for(let offset=0;offset<ids.length;offset++){
  const id=ids[(start+offset)%ids.length],p=providers.find(p=>p.id===id);
  if(p.eligible===true)return id;
 }
 return null;
}
export function completeCircularProvider(id,outcome,now=Date.now()){
 if(!["success","failure","pending"].includes(outcome))throw Error("invalid_provider_outcome");
 return {last:id,failed:outcome==="failure",pending:outcome==="pending",nextAt:outcome==="failure"?nextCircleAt(now):now};
}
