// AION Workers AI router: ledger fail-closed 10000 neurons/day, reset 00:00 UTC
export const NEURONS_DAY=10000;
export const fluxCost=(w,h,steps)=>Math.ceil(w/512)*Math.ceil(h/512)*4.8+steps*9.6;
export async function keyframe(env,prompt,used){
  const cost=fluxCost(720,1280,4);
  if(used+cost>NEURONS_DAY) throw new Error('neurons quota exhausted, retry after 00:00 UTC');
  return env.AI.run('@cf/black-forest-labs/flux-1-schnell',{prompt,steps:4});
}
