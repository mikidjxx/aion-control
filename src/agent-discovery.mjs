import {repoOf} from "./shared-skills.mjs";
import {notAnOffer} from "./opportunity-eligibility.mjs";
// Rotating targeted queries; discovery is not authorization or proof of reward.
const profiles={
 "Crypto Work":["bounty reward USDC","paid bounty documentation","bounty reward translation"],
 "Node & Network":["incentivized testnet node rewards","open source relayer bounty","public RPC monitoring bounty"],
 "Dust & Rewards":["crypto airdrop gasless official launch","token giveaway no deposit official","keeper execution reward sponsored gas","public protocol maintenance bounty","testnet incentivized rewards","crypto faucet mainnet free rewards"],
 "Test & Earn":["bounty QA testing","paid bug reproduction bounty","bounty test automation"],
 "Survey Agent":["AI agent paid evaluation tasks","machine respondent benchmark reward","automated factual evaluation bounty"]
};
export function agentQuery(agent,slot){
 const list=profiles[agent];
 return list?list[Math.floor(slot/5)%list.length]:null;
}
export function publicLeads(agent,results){
 if(!["Crypto Work","Test & Earn","Node & Network","Survey Agent","Dust & Rewards"].includes(agent))return [];
 const leads=[];
 for(const r of results){
 if(r.name!=="githubissues"||!Array.isArray(r.data?.items))continue;
 for(const item of r.data.items.slice(0,5)){
 if(!Number.isSafeInteger(item?.id)||typeof item.title!=="string"||typeof item.html_url!=="string")continue;
 if(!/^https:\/\/github\.com\/[\w.-]+\/[\w.-]+\/issues\/\d+$/.test(item.html_url))continue;
 const evidence=[item.title,...(Array.isArray(item.labels)?item.labels.map(l=>l?.name):[])].join(" ");
 if(!/\b(bounty|reward|paid|usdc|usdt|airdrop|giveaway|faucet)\b/i.test(evidence))continue;
 if(notAnOffer(item))continue;
 leads.push({id:"github-issue:"+item.id,title:item.title.slice(0,300),url:item.html_url});
 }
 }
 return leads;
}
export async function savePublicLeads(db,agent,results,avoid=new Set()){
 const all=publicLeads(agent,results),leads=all.filter(l=>!avoid.has(repoOf(l.url)));let inserted=0;
 for(let i=0;i<leads.length;i+=20){
  const part=leads.slice(i,i+20);
  const r=await db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES "+part.map(()=>"(?,?,?,?,'discovered')").join(",")).bind(...part.flatMap(lead=>[lead.id,agent,lead.url,lead.title])).run();
  inserted+=r.meta.changes??0;
 }
 return {unverifiedLeads:leads.length,inserted,avoided:all.length-leads.length,authorized:0};
}
