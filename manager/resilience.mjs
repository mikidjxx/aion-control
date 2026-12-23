// In-memory circuit breaker; no quota bypass or automatic account creation.
export function resilient(provider,{threshold=2,cooldownMs=300000,now=Date.now}={}){
 let failures=0,until=0,busy=false;
 return {...provider,async complete(args){
 if(busy||now()<until)throw Error("Provider cooling down or busy");
 busy=true;
 try{const r=await provider.complete(args);failures=0;return r;}
 catch(e){if(++failures>=threshold){until=now()+cooldownMs;failures=0;}throw e;}
 finally{busy=false;}
 },health(){return {id:provider.id,busy,cooldownUntil:until,failures};}};
}
