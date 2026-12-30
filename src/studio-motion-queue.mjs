// Keep the free offer's expiry guard and distinguish a real clip from a camera fallback.
export const motionQueueEnabled=(env,now,freeUntil,pixelsterReady=false)=>!!(env.VIDEO&&(pixelsterReady||env.AGNES_API_KEY&&now<freeUntil||env.AION_MEDIA_PARALLEL==="true"&&env.HF_TOKEN));
export const MOTION_DEADLINE=2*3600000;
export function motionQueueDecision(job,now,cameraAvailable){
 if(!job)return "submit";
 if(["ready","failed"].includes(job.state))return "camera";
 if(cameraAvailable&&now-job.created_at>=MOTION_DEADLINE&&["waiting","making"].includes(job.state))return "retire";
 return "wait";
}

// Allow one work item per independent provider; don't start a second lane into an exhausted DB budget.
export function runSecondLane(env,first,queries=0){
 return !!env.HF_TOKEN&&queries<=18&&(env.AION_MEDIA_PARALLEL==="true"||!["asked","ready"].includes(first.did));
}
// Leave the last 5% of both observed ZeroGPU quota dimensions unused. Missing counters fail closed.
export function hfQuotaAvailable(quota){
 const valid=q=>Number.isFinite(q?.left)&&Number.isFinite(q?.of)&&q.of>0&&q.left>=0&&q.left<=q.of;
 if(!valid(quota?.turns)||!valid(quota?.seconds))return null;
 return {turns:Math.max(0,quota.turns.left-Math.ceil(quota.turns.of*.05)),seconds:Math.max(0,quota.seconds.left-Math.ceil(quota.seconds.of*.05))};
}
export function hfMotionBudget(quota){const q=hfQuotaAvailable(quota);return !!q&&q.turns>0&&q.seconds>0;}
export const motionBuffer=env=>env.AION_MEDIA_PARALLEL==="true"&&env.AGNES_API_KEY&&env.HF_TOKEN?4:2;
