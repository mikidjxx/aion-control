import {readQuota} from "./hf-motion.mjs";
import {reserveZeroGPU} from "./zerogpu-admission.mjs";
import {autorizzaChiamata} from "./audit-guard.mjs";

// A new reservation is required for every submission, including alternative queues.
// No automatic release on timeout: the provider may have accepted the work.
export function zeroGPUAdmission({db,token,seconds,fetcher=fetch,clock=Date.now}){
 return async()=>{
  if(!db||!token||!Number.isSafeInteger(seconds)||seconds<=0)return false;
  // Gate audit unico PRIMA della chiamata esterna (readQuota/submit):
  // guard commerciale fail-closed + tetto pool ZeroGPU condiviso 300s.
  if(!autorizzaChiamata("hf-zerogpu",{quantita:seconds}).ok)return false;
  try{
   const observedAt=clock();
   const quota=await readQuota({token,fetcher});
   return await reserveZeroGPU(db,{id:crypto.randomUUID(),seconds,quota,observedAt,now:clock()});
  }catch{return false}
 };
}
