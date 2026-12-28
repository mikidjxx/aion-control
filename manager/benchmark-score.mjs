// Pure aggregation: no network calls, no provider activation, no spending.
export const benchmarkWeights=Object.freeze({reasoning:20,coding:20,accuracy:15,planning:15,creativity:10,speed:10,efficiency:10});
export function benchmarkScore(scores){
 if(!scores||typeof scores!=="object")return null;
 let sum=0;
 for(const [key,weight] of Object.entries(benchmarkWeights)){
  const value=scores[key];
  if(typeof value!=="number"||!Number.isFinite(value)||value<0||value>100)return null;
  sum+=value*weight;
 }
 return Math.round(sum)/100;
}
export function rankBenchmarks(rows){
 return rows.map(r=>({provider:r.provider,score:benchmarkScore(r.scores)}))
 .filter(r=>typeof r.provider==="string"&&r.provider.length>0&&r.score!==null)
 .sort((a,b)=>b.score-a.score||a.provider.localeCompare(b.provider));
}
