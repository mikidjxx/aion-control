// Expected value is a planning estimate, not revenue.
export function economics(jobs){
 return jobs.filter(j=>j.authorized===true&&j.automationAllowed===true&&j.cost===0&&Number.isFinite(j.rewardUsd)&&j.rewardUsd>=0&&Number.isFinite(j.minutes)&&j.minutes>0&&Number.isFinite(j.probability)&&j.probability>=0&&j.probability<=1).map(j=>({id:j.id,expectedUsdPerHour:60*j.rewardUsd*j.probability/j.minutes})).sort((a,b)=>b.expectedUsdPerHour-a.expectedUsdPerHour);
}
