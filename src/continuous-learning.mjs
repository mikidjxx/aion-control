import {collectCooldowns,sourceGroup} from "./source-cooldown.mjs";
// Shared, local learning from bounded historical observations. External text is data only.
// Rewards in this module are scores for prioritization, never wallet balances.
const DOMAIN_SOURCES={
 "Crypto Work":["githubissues","hackernews","github","gdelt"],
 "Node & Network":["githubissues","github","bitcoin","crates","hackernews"],
 "Dust & Rewards":["githubissues","hackernews","gdelt","github"],
 "Test & Earn":["githubissues","hackernews","pypi","github","stackexchange"],
 "Survey Agent":["githubissues","hackernews","crossref","europepmc"]
};
const money=/\b(?:bounty|reward|compensation|paid|payment|prize|airdrop|faucet)\b/i;
const explicitAmount=/(?:\b\d+(?:[.,]\d+)?\s*(?:USD|EUR|USDC|USDT|ETH|SOL|BTC)\b|\$\s*\d+(?:[.,]\d+)?)/i;
const auto=/\b(?:AI agents?|automated submissions?|automation allowed|bots? allowed)\b/i;
const nonvalue=/\b(?:testnet|sepolia|devnet|sandbox)\b/i;
const timeValue=x=>Date.parse(x)||0;
const clamp=x=>Math.min(1,Math.max(0,Number(x)||0));
function decode(x,fallback){try{return typeof x==="string"?JSON.parse(x):x??fallback}catch{return fallback}}
function list(x){return Array.isArray(x)?x:[]}
function recency(row,now){const t=timeValue(row.started_at??row.finished_at);return t?Math.pow(.5,Math.max(0,now-t)/(7*86400000)):1}
function entries(data){
 if(Array.isArray(data))return data;
 if(!data||typeof data!=="object")return [];
 return [data.items,data.hits,data.jobs,data.tasks,data.data,data.articles,data.message?.items,data.resultList?.result,data.results,data.crates,data.query?.search].find(Array.isArray)??[];
}
export function observeSources(results,review={}){
 const candidates=list(review.candidates);
 return results.slice(0,10).map(r=>{
  const rows=list(entries(r.data)).slice(0,12), ids=new Set();
  let mentioned=0,amountMention=0,automationMention=0,testnetMention=0;
  for(const entry of rows){
   if(!entry||typeof entry!=="object")continue;
   const title=String(entry.title??entry.name??entry.full_name??"").slice(0,220);
   const id=String(entry.id??entry.objectID??entry.html_url??entry.url??title).slice(0,300);
   if(!id||ids.has(id))continue;ids.add(id);
   const body=(title+" "+String(entry.body??entry.description??entry.story_text??"").slice(0,1400));
   if(money.test(body))mentioned++;
   if(money.test(body)&&explicitAmount.test(body)&&!nonvalue.test(body))amountMention++;
   if(auto.test(body))automationMention++;
   if(nonvalue.test(body))testnetMention++;
  }
  const reviewed=candidates.filter(x=>x.source===r.name);
  return {source:r.name,ok:r.data!=null,items:ids.size,rewardMention:mentioned,amountMention,automationMention,testnetMention,
    reviewable:reviewed.length,quality:clamp((amountMention*2+Math.min(mentioned,3)+Math.min(reviewed.length,2))/10)};
 });
}
export async function readShared(db){
 const rows=await db.prepare(`SELECT agent,started_at,
 json_extract(CASE WHEN json_valid(summary) THEN summary ELSE '{}' END,'$.sources') AS sources,
 json_extract(CASE WHEN json_valid(summary) THEN summary ELSE '{}' END,'$.optional.learning.feedback.sources') AS feedback,
 json_extract(CASE WHEN json_valid(summary) THEN summary ELSE '{}' END,'$.optional.primary.closedUrls') AS closedUrls
 FROM agent_runs WHERE finished_at IS NOT NULL AND agent IN
 ('Crypto Work','Node & Network','Dust & Rewards','Test & Earn','Survey Agent','Free Rewards Radar')
 ORDER BY started_at DESC LIMIT 100`).all();
 return (rows.results??[]).map(r=>({agent:r.agent,started_at:r.started_at,sources:decode(r.sources,[]),feedback:decode(r.feedback,[]),closedUrls:decode(r.closedUrls,[])}));
}
export function trainSourcePolicy(agent,base,own,shared,slot,now=Date.now()){
 const options=[...new Set([...base,...(DOMAIN_SOURCES[agent]??[])])], stats=Object.fromEntries(options.map(s=>[s,{source:s,attempts:0,successes:0,quality:0,sharedAttempts:0,ownAttempts:0,weighted:0}]));
 function consume(row,other){
  const summary=decode(row.summary,{});
  const sources=list(row.sources??summary.sources);
  const feedback=list(row.feedback??summary.optional?.learning?.feedback?.sources);
  const w=recency(row,now)*(other?.35:1);
  for(const x of sources){
   if(!Object.hasOwn(stats,x.source)||x.skipped===true)continue;
   const z=stats[x.source], obs=feedback.find(f=>f.source===x.source);
   z.attempts++;z.sharedAttempts+=Number(other);z.ownAttempts+=Number(!other);z.weighted+=w;
   if(x.ok){z.successes+=w;z.quality+=w*clamp(obs?.quality)}
  }
 }
 for(const r of own.slice(0,100))consume(r,false);
 for(const r of shared.slice(0,100))if(r.agent!==agent)consume(r,true);
 const ranking=Object.values(stats).map(x=>{
  const reliability=(x.successes+1)/(x.weighted+2),quality=x.quality/(x.weighted+1);
  return {source:x.source,attempts:x.attempts,ownAttempts:x.ownAttempts,sharedAttempts:x.sharedAttempts,reliability:Number(reliability.toFixed(3)),quality:Number(quality.toFixed(3)),
   score:Number((.65*reliability+.35*quality+.18/Math.sqrt(x.weighted+1)).toFixed(4))};
 }).sort((a,b)=>b.score-a.score);
 const cooldowns=collectCooldowns([...own,...shared],now);
 // A source that never answered in the runs on record takes ten seconds of each search for nothing. It is left out until
 // those runs are no longer among the ones read here, then it gets another chance.
 const silent=new Set(ranking.filter(x=>x.attempts>=5&&!stats[x.source].successes).map(x=>x.source));
 const available=ranking.filter(x=>!(cooldowns[sourceGroup(x.source)]>now)&&!silent.has(x.source));
 const first=available.slice(0,2).map(x=>x.source), alternatives=available.filter(x=>!first.includes(x.source)).sort((a,b)=>a.ownAttempts-b.ownAttempts||b.score-a.score);
 const explore=alternatives[Math.floor(slot/5)%Math.max(1,alternatives.length)]?.source;
 return {selected:[...first,...(explore?[explore]:[])],ranking,cooldowns,blockedSources:ranking.filter(x=>cooldowns[sourceGroup(x.source)]>now).map(x=>({source:x.source,retryAt:cooldowns[sourceGroup(x.source)]})),silentSources:[...silent],sharedObservations:shared.filter(r=>r.agent!==agent).length,reason:"reliability_quality_and_exploration",metric:"observed_source_quality_not_earnings"};
}
export function runFeedback(results,review,revenue,leads){
 const sources=observeSources(results,review);
 const evidence=sources.reduce((n,x)=>n+x.amountMention,0), checked=sources.filter(x=>x.ok).length;
 return {sources,checked,newLeads:Math.max(Number(revenue?.inserted)||0,0)+Math.max(Number(leads?.inserted)||0,0),rewardEvidenceMentions:evidence,verifiedEarnings:false};
}
