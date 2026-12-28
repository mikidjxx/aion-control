// Keep the free offer's expiry guard and distinguish a real clip from a camera fallback.
export const motionQueueEnabled=(env,now,freeUntil)=>!!(env.VIDEO&&env.AGNES_API_KEY&&now<freeUntil);
export const MOTION_DEADLINE=2*3600000;
export function motionQueueDecision(job,now,cameraAvailable){
 if(!job)return "submit";
 if(["ready","failed"].includes(job.state))return "camera";
 if(cameraAvailable&&now-job.created_at>=MOTION_DEADLINE&&["waiting","making"].includes(job.state))return "retire";
 return "wait";
}
