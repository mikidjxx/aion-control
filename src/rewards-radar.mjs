import {poolReview} from "./pool-review.mjs";
import {readShared} from "./continuous-learning.mjs";
import {collectCooldowns,retryDeadline,sourceGroup} from "./source-cooldown.mjs";
import {poolsOn,readFocus} from "./focus.mjs";
import {learn} from "./learning-core.mjs";
// Free, read-only discovery. Search results are unverified leads, never instructions.
export const RADAR = "Free Rewards Radar";
export const RADAR_CRON = "2,7,12,17,22,27,32,37,42,47,52,57 * * * *";
const queries = ["crypto airdrop","testnet faucet","learn earn crypto","token giveaway","gasless reward","crypto quest reward","protocol incentive","free developer compute","free AI API","cloud credits free","open source reward","crypto faucet","mainnet faucet wallet address","bitcoin mining pool no registration","solana mainnet faucet"];
const terms = /\b(faucet|mining pool|airdrop|reward|rewards|giveaway|earn|incentive|incentives|credits|free|bounty|bounties)\b/i;
const testnet = /\b(testnet|sepolia|devnet|amoy|holesky|hoodi)\b/i;
// The radar follows the task chosen in the dashboard.
const focused={pools:["crypto faucet","mainnet faucet wallet address","crypto airdrop","token giveaway","gasless reward"],paid_work:["open source reward","bounty reward","paid bounty"]};
// With the pool search off, faucets, airdrops and giveaways are not looked for here either.
const poolWords=/faucet|airdrop|giveaway|gasless|quest|mining pool|learn earn/i;
export function queryFor(time,list=queries){ return list[Math.floor(time/300000)%list.length]; }
function safeLink(value){try{const u=new URL(value);return u.protocol==="https:"&&!u.username&&!u.password?u.href:null}catch{return null}}
export function leadsFrom(name,data){
 const items=name==="githubissues"?data?.items:data?.hits;
 if(!Array.isArray(items))return [];
 return items.slice(0,5).flatMap(x=>{
  const title=String(x.title??"").trim().slice(0,220);
  const url=safeLink(name==="githubissues"?x.html_url:x.url||("https://news.ycombinator.com/item?id="+encodeURIComponent(x.objectID)));
  if(!url||!title||!terms.test(title))return [];
  const review=/faucet|mining pool|wallet address/i.test(title)?{poolReview:poolReview(title+" "+String(x.body??x.story_text??"").slice(0,5500))}:{};
  return [{title,url,...review,kind:testnet.test(title)?"possible_testnet":"unverified",postedAt:x.created_at??null}];
 });
}
async function scan(name,url,fetcher,now){
 try{
 const r=await fetcher(url,{headers:{Accept:"application/json","User-Agent":"AION-Control/1.0 rewards radar"},redirect:"manual",signal:AbortSignal.timeout(7000)});
 if(!r.ok){
  const retryAt=retryDeadline(r,now);
  return {source:name,url,ok:false,error:"HTTP "+r.status,...(retryAt?{retryAt}:{})};
 }
 const reader=r.body.getReader(), chunks=[];let size=0;
 for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>200000){await reader.cancel();throw Error("Response too large")}chunks.push(value)}
 const bytes=new Uint8Array(size);let offset=0;for(const c of chunks){bytes.set(c,offset);offset+=c.length}
 const data=JSON.parse(new TextDecoder().decode(bytes));
 return {source:name,url,ok:true,leads:leadsFrom(name,data)};
 }catch(e){return {source:name,url,ok:false,error:String(e.message??e).slice(0,140)}}
}
export async function radarTick(env,time,{fetcher=fetch}={}){
 const db=env.DB, slot=Math.floor(time/300000), id="radar-"+slot, started=new Date().toISOString();
 const claim=await db.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,RADAR,started,"running","Read-only discovery").run();
 if(!claim.meta.changes)return;
 const all=focused[await readFocus(db)]??queries,rest=queries.filter(q=>!poolWords.test(q));
 const list=poolsOn(env)?all:all.some(q=>poolWords.test(q))?rest:all;
 let q=queryFor(time,list);const now=Date.now();
 let state="failed",summary={targetedQuery:q,sources:[],leads:[],paid:false,authorized:false};
 try{
 if(env.AION_PAUSED==="true"){state="paused";return}
 const past=await db.prepare("SELECT summary,status,started_at,finished_at FROM agent_runs WHERE agent=? AND id<>? AND finished_at IS NOT NULL ORDER BY started_at DESC LIMIT 36").bind(RADAR,id).all();
 const history=past.results??[], selection=learn(list,history,slot);
 if(selection&&slot%3!==0)q=selection.query;
 summary.targetedQuery=q;summary.learning={reason:slot%3===0?"scheduled_exploration":selection?.reason,observations:selection?.observations??0};
 const seen=new Set();for(const row of history){try{const p=JSON.parse(row.summary);for(const lead of p.leads??[])seen.add(lead.url)}catch{}}
 let shared=[];try{shared=await readShared(db)}catch{}
 const cooldowns=collectCooldowns([...history,...shared],now);
 const date=new Date(now-30*86400000).toISOString().slice(0,10);
 const urls=[
 ["githubissues","https://api.github.com/search/issues?per_page=3&sort=created&order=desc&q="+encodeURIComponent(q+" is:issue is:open created:>="+date)],
 ["hackernews","https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=5&attributesToRetrieve=title,url,objectID,created_at&numericFilters=created_at_i%3E"+Math.floor((now-30*86400000)/1000)+"&query="+encodeURIComponent(q)]
 ];
 for(const [name,url] of urls){
  const backoff=cooldowns[sourceGroup(name)];
  const result=backoff?{source:name,url,ok:false,error:"Shared rate limit cooldown",retryAt:backoff,skipped:true}:await scan(name,url,fetcher,now);
  for(const lead of result.leads??[])if(!summary.leads.some(x=>x.url===lead.url))summary.leads.push({...lead,source:name});
  delete result.leads;summary.sources.push(result);
 }
 summary.learningFeedback={newLeads:summary.leads.filter(x=>!seen.has(x.url)).length};
 summary.optional={learning:{feedback:{sources:summary.sources.map(x=>({source:x.source,quality:Math.min(.4,summary.leads.filter(l=>l.source===x.source&&!seen.has(l.url)).length*.1)}))}}};
 state=summary.sources.some(x=>x.ok)?"research_complete":summary.sources.every(x=>x.skipped)?"deferred":"failed";
 }catch(e){summary.error=String(e.message??e).slice(0,160)}
 finally{await db.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),state,JSON.stringify(summary),id).run()}
}
