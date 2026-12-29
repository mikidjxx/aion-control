import {readQuota} from "./hf-motion.mjs";
import {reserveZeroGPU} from "./zerogpu-admission.mjs";

// A new reservation is required for every submission, including alternative queues.
// No automatic release on timeout: the provider may have accepted the work.
export function zeroGPUAdmission({db,token,seconds,fetcher=fetch,clock=Date.now}){
 return async()=>{
  if(!db||!token||!Number.isSafeInteger(seconds)||seconds<=0)return false;
  try{
   const observedAt=clock();
   const quota=await readQuota({token,fetcher});
   return await reserveZeroGPU(db,{id:crypto.randomUUID(),seconds,quota,observedAt,now:clock()});
  }catch{return false}
 };
}
