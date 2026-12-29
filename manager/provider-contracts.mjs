import {scoutProviders} from "./scout-providers.mjs";
import {researchServices} from "./research-services.mjs";
// What each engine's own pages allow on the free plan, and the lower limits AION keeps. The readable version is
// docs/contratti-motori.md. The manager copies these limits into D1, so change them here and not in the database.
// null means no public daily limit found, never a promise of unlimited service. D1 still enforces a finite local maximum.
// Paid/trial-only, evaluation-only or contradictory plans are suspended until re-reviewed.
export const productionBlocks=Object.freeze({cerebras:"Solo crediti di prova a scadenza, non quota ricorrente",sambanova:"SambaCloud Preview: valutazione, non produzione",huggingface:"Inference Providers senza crediti mensili per utenti Free",together:"API richiede acquisto di crediti",deepinfra:"Nessun piano gratuito ricorrente verificato",fireworks:"Inferenza a consumo; credito ricorrente non verificato",mistral:"Piano Free senza API di inferenza"});
export const productionBlock=name=>productionBlocks[name]??null;
export const contracts=Object.freeze({
 ...Object.fromEntries(Object.entries(scoutProviders).map(([name,s])=>[name,{official:s.official,aion:{day:s.day,minute:s.minute,...(name==='freeagent'?{tokensDay:150000,tokensCall:14000}:name==='gonka'?{tokensDay:29000,tokensCall:14000}:name==='aether'?{tokensDay:900000,tokensCall:14000}:name==='clod'?{tokensDay:180000,tokensCall:2500}:name==='freeai'?{tokensDay:27000,tokensCall:1000}:name==='dlnew'?{tokensDay:85000,tokensCall:2500}:{})},source:s.source}])),
 ...Object.fromEntries(Object.entries(researchServices).map(([name,s])=>[name,{official:s.official,aion:{day:s.day,minute:s.minute},source:s.source,checked:s.checked}])),
 aisense:{official:{day:5000},aion:{day:1,minute:1},source:"https://aisense.no/free-public-apis"},
 // tokensCall is what a call without a measure is assumed to cost (measured average: 1,500). With the 8,000 a single call may
 // reach at most, nine failed calls closed the engine for the day with 14 calls and 79,000 tokens still free.
 groq:{official:{minute:10,day:100,tokensMinute:8000,tokensDay:200000},aion:{minute:1,day:90,tokensDay:180000,tokensCall:1500},source:"https://console.groq.com/docs/rate-limits"},
 cloudflare:{official:{minute:300,day:null,neuronsDay:10000},aion:{minute:20,day:700,neuronsDay:7000,neuronsCall:10},source:"https://developers.cloudflare.com/workers-ai/platform/pricing/"},
 sealion:{official:{minute:10,day:null},aion:{minute:9,day:null},source:"https://docs.sea-lion.ai/guides/inferencing/api"},
 requesty:{official:{minute:20,day:200},aion:{minute:19,day:190},source:"https://docs.requesty.ai/features/free-models"},
 kilo:{official:{minute:null,hour:200,day:null},aion:{minute:3,day:null},source:"https://kilo.ai/docs/gateway/usage-and-billing"},
 blockrun:{official:{minute:10,hour:100,day:null},aion:{minute:1,day:null},source:"https://blockrun.ai/free"},
 zai:{official:{minute:null,day:null},aion:{minute:1,day:60},source:"https://docs.z.ai/guides/overview/pricing"},
 inferaft:{official:{minute:null,day:null,concurrent:2,tokensDay:5000000},aion:{minute:4,day:1000,tokensDay:4500000,tokensCall:2000},source:"https://inferaft.com/pricing"},
 ai_horde:{official:{minute:null,day:null},aion:{minute:2,day:null},source:"https://github.com/db0/AI-Horde"},
 openrouter:{official:{minute:20,day:50},aion:{minute:19,day:47},source:"https://openrouter.ai/docs/api-reference/limits"},
 ovhcloud:{official:{minute:2,day:null},aion:{minute:1,day:null},source:"https://docs.ovhcloud.com/en/guides/public-cloud/ai-machine-learning/ai-endpoints-capabilities"}
});
// No published daily number, but finite local paced cap.
export const steady=name=>!!contracts[name]&&contracts[name].aion.day===null;
// D1 needs a number: without a daily cap it is a whole day at the pace per minute, which can never be exceeded.
const daily=a=>a.day??a.minute*1440;
export const contractsChecked="2026-12-27";
// Sets limits only. It never enables an engine or confirms that it is free.
export async function syncContracts(db){
 const rows=Object.entries(contracts).map(([name,c])=>[name,daily(c.aion),c.aion.minute,c.source,c.checked??contractsChecked]);
 for(let i=0;i<rows.length;i+=20){const part=rows.slice(i,i+20);
 await db.prepare("INSERT INTO ai_provider_limits(provider,daily_limit,minute_limit,reviewed,evidence_ref,reviewed_at) VALUES "+part.map(()=>"(?,?,?,1,?,?)").join(",")+
  ` ON CONFLICT(provider) DO UPDATE SET daily_limit=excluded.daily_limit,minute_limit=excluded.minute_limit,reviewed=1,evidence_ref=excluded.evidence_ref,reviewed_at=excluded.reviewed_at
  WHERE daily_limit<>excluded.daily_limit OR minute_limit<>excluded.minute_limit OR reviewed<>1 OR evidence_ref<>excluded.evidence_ref OR reviewed_at<>excluded.reviewed_at`).bind(...part.flat()).run();}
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

