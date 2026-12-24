// What each engine's own pages allow on the free plan, and the lower limits AION keeps. The readable version is
// docs/contratti-motori.md. The manager copies these limits into D1, so change them here and not in the database.
// null: the provider publishes no such limit, so the AION value is a choice of ours.
export const contracts=Object.freeze({
 groq:{official:{minute:10,day:100,tokensMinute:8000,tokensDay:200000},aion:{minute:4,day:95,tokensDay:190000,tokensCall:1500},source:"https://console.groq.com/docs/rate-limits"},
 cloudflare:{official:{minute:300,day:null,neuronsDay:10000},aion:{minute:20,day:400,neuronsDay:8000,neuronsCall:20},source:"https://developers.cloudflare.com/workers-ai/platform/pricing/"},
 sealion:{official:{minute:10,day:null},aion:{minute:9,day:1000},source:"https://docs.sea-lion.ai/guides/inferencing/api"},
 requesty:{official:{minute:20,day:200},aion:{minute:18,day:180},source:"https://docs.requesty.ai/features/free-models"},
 kilo:{official:{minute:null,hour:200,day:null},aion:{minute:3,day:1000},source:"https://kilo.ai/docs/gateway/usage-and-billing"},
 zai:{official:{minute:null,day:null},aion:{minute:2,day:100},source:"https://docs.z.ai/guides/overview/pricing"},
 openrouter:{official:{minute:20,day:50},aion:{minute:18,day:50},source:"https://openrouter.ai/docs/api-reference/limits"},
 ovhcloud:{official:{minute:2,day:null},aion:{minute:2,day:100},source:"https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities"}
});
export const contractsChecked="2026-12-24";
// Sets limits only. It never enables an engine or confirms that it is free.
export async function syncContracts(db){
 const rows=Object.entries(contracts).map(([name,c])=>[name,c.aion.day,c.aion.minute,c.source,contractsChecked]);
 await db.prepare("INSERT INTO ai_provider_limits(provider,daily_limit,minute_limit,reviewed,evidence_ref,reviewed_at) VALUES "+rows.map(()=>"(?,?,?,1,?,?)").join(",")+
  ` ON CONFLICT(provider) DO UPDATE SET daily_limit=excluded.daily_limit,minute_limit=excluded.minute_limit,reviewed=1,evidence_ref=excluded.evidence_ref,reviewed_at=excluded.reviewed_at
  WHERE daily_limit<>excluded.daily_limit OR minute_limit<>excluded.minute_limit OR reviewed<>1 OR evidence_ref<>excluded.evidence_ref OR reviewed_at<>excluded.reviewed_at`).bind(...rows.flat()).run();
}
// Calls that the daily token or neuron allowance still covers. Unmeasured calls count as average ones.
export function callsLeft(p){
 const a=contracts[p.provider]?.aion;let left=Infinity;
 for(const [limit,least,sum] of [[a?.tokensDay,a?.tokensCall,p.tokens],[a?.neuronsDay,a?.neuronsCall,p.neurons]]){
  if(!limit)continue;
  const measured=sum==null?0:p.measured||0,each=Math.max(least,measured?sum/measured:0);
  left=Math.min(left,Math.floor((limit-(sum??0)-each*Math.max(0,(p.used||0)-measured))/each));
 }
 return Math.max(0,left);
}
