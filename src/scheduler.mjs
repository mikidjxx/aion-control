import {cachedProjection} from "./secondary-db.mjs";
import {FOCUSES,poolsOn,readFocus,workOn} from "./focus.mjs";
import {poolCycle} from "./pool-finder.mjs";
import {eurRates} from "./coin-value.mjs";
import {readMinimum} from "./opportunity-value.mjs";
import {enqueueEvidenceAudit} from "./internal-tasks.mjs";
import {routeAgentReview} from "./agent-review-router.mjs";
import {resolvePrimary} from "./primary-evidence.mjs";
import {buildBrief,localReview,isolate,providerStatus} from "./adviser.mjs";
import {planFleet,recordManager,finalizeManager} from "./fleet-manager.mjs";
import {readShared,trainSourcePolicy,runFeedback} from "./continuous-learning.mjs";
import {learn,anomalies} from "./learning-core.mjs";
import {chooseQuery,moneySnapshot} from "./money-engine.mjs";
import {reviewEvidence} from "./execution-intelligence.mjs";
import {cloudCompute} from "./cloud-compute.mjs";
import {poolReason} from "./free-pool.mjs";
import {monitorResources} from "./resource-manager.mjs";
import {discoverAgent,probeMcp} from "./agent-network.mjs";
import {agentQuery,savePublicLeads} from "./agent-discovery.mjs";
import {persistCandidates} from "./opportunity-store.mjs";
import {readSkills,chooseSearches} from "./shared-skills.mjs";
import {recall} from "./memory.mjs";
import {autonomousPlan,nextStep} from "./autonomy.mjs";
import {publicReason} from "./public-reasoner.mjs";
import {discoverMarkets} from "./markets.mjs";
import {research} from "./knowledge.mjs";
import {deepStudy} from "./deep-study.mjs";
const jobs=[
["Crypto Work","crypto paid open source bounty",["githubissues","hackernews","github"]],
["Node & Network","blockchain node rewards program",["githubissues","github","bitcoin"]],
["Dust & Rewards","wallet recovery official documentation",["githubissues","hackernews","gdelt"]],
["Test & Earn","paid software testing bounty",["githubissues","hackernews","pypi"]],
["Survey Agent","paid research participation platform",["githubissues","hackernews","crossref"]]];
export async function tick(env,time,options={}){
 if(!env.DB)throw Error("D1 missing");
 const slot=Math.floor(time/300000), fallback=slot%jobs.length;
 // Finish due durable internal work before discovering more candidates.
 if(env.AION_PAUSED!=="true"&&options.focus!=="pools"){
  let pending=null;
  try{pending=await env.DB.prepare("SELECT id FROM internal_tasks WHERE status IN ('queued','running') AND available_at<=? AND attempts<3 ORDER BY created_at,id LIMIT 1").bind(Date.now()).first()}catch{}
  if(pending)return {status:"pending_internal_work",task:pending.id};
 }
 let manager={selected:jobs[fallback][0],index:fallback,reason:"fallback_rotation",queue:[],externalActions:false,spendAuthorized:false};
 // A pool round already knows its agent: asking the coordinator would only cost reads.
 const round=options.focus==="pools";
 if(round&&!poolsOn(env))return;
 if(env.AION_PAUSED!=="true"&&!round){try{manager=await planFleet(env.DB,jobs,time)}catch{}}
 if(Number.isInteger(options.agentIndex)&&options.agentIndex>=0&&options.agentIndex<jobs.length)manager={...manager,index:options.agentIndex,selected:jobs[options.agentIndex][0],reason:'bounded_fleet'};
 if(manager.index===null){const managerId=await recordManager(env.DB,time,manager);await finalizeManager(env.DB,managerId,manager,{status:"all_agents_busy"});return;}
 const [agent,query,sources]=jobs[manager.index];
 const begun=Date.now(),id="cron-"+slot+(options.runKey?"-"+options.runKey:""), started=new Date().toISOString();
 const claim=await env.DB.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,status,summary) VALUES(?,?,?,?,?)").bind(id,agent,started,"running","Read-only discovery").run();
 if(!claim.meta.changes)return;
 // The first part of the work is stored before the study starts, so that nothing is lost if the study is cut short.
 const study=async(summary,spare,fetched)=>{
  await env.DB.prepare("UPDATE agent_runs SET summary=? WHERE id=?").bind(JSON.stringify(summary),id).run();
  // Optional study must not consume production tokens after the assigned work is done.
  if(env.AION_BACKGROUND_STUDY!=="true")return {status:"skipped",reason:"completion_first"};
  return isolate(()=>deepStudy(env,agent,{begun,spare,fetched,latest:options.latest}));
 };
 let managerId;if(!round)try{managerId=await recordManager(env.DB,time,manager)}catch{}
 try{
 const focus=options.focus??await readFocus(env.DB);
 if(focus==="pools"&&poolsOn(env)&&env.AION_PAUSED!=="true"){
  // Every agent works on free pools: its own source, then the shared checks.
  const {ok,ai,...r}=await poolCycle(env,agent,slot,{prices:await eurRates(env.DB).catch(()=>null),least:await readMinimum(env.DB,"pools")}),status=ok?"research_complete":"failed";
  const summary={focus,...r,publicLeads:{unverifiedLeads:r.pools.listed,inserted:r.pools.inserted,authorized:0},optional:{manager:{reason:manager.reason,selected:agent},freeReason:ai},
   ai:{provider:ai.provider??"local",status:ai.status,advice:ai.advice??null,authorizedAction:false,credited:false}};
  summary.study=await study(summary,3,r.sources.length+2*r.pools.checked+(ai.attempts?.length??0));
  await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),status,JSON.stringify(summary),id).run();
  await finalizeManager(env.DB,managerId,manager,{status,query:r.targetedQuery,sources:r.sources.map(x=>x.source),newLeads:r.pools.inserted,provider:ai.provider,aiStatus:ai.status}).catch(()=>{});
  return;
 }
 if(!workOn(env)&&env.AION_PAUSED!=="true"){
  // No jobs are looked for: the whole session goes to the crafts of the studio.
  const summary={focus:"studio",sources:[],optional:{manager:{reason:manager.reason,selected:agent}},ai:{provider:"local",status:"local",authorizedAction:false,credited:false}};
  if(agent==="Crypto Work")summary.optional.resources=await isolate(()=>monitorResources(env));
  summary.study=await study(summary,3,agent==="Crypto Work"?4:0);
  const status=summary.study?.status==="unavailable"?"failed":"research_complete";
  await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),status,JSON.stringify(summary),id).run();
  await finalizeManager(env.DB,managerId,manager,{status,sources:[],newLeads:0}).catch(()=>{});
  return;
 }
 const memory=await recall(env.DB,agent);
 const decision=autonomousPlan({sources,history:memory.history,paused:env.AION_PAUSED==="true",slot});
 if(decision.action==="idle"){await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),"paused",JSON.stringify(decision),id).run();await finalizeManager(env.DB,managerId,manager,{status:"paused"}).catch(()=>{});return;}
 let shared=[];try{shared=(await cachedProjection(env,"shared-learning-v1",()=>readShared(env.DB),{ttlMs:900000,staleMs:3600000,now:time})).value}catch{}
 const sourcePolicy=trainSourcePolicy(agent,sources,memory.history,shared,slot);
 const ranked=sourcePolicy.selected; // An empty selection means all sources are cooling down; do not bypass the policy.
 const chosen=FOCUSES[focus].queries?.[agent];
 // What any agent learned reaches all of them: good searches are added, useless ones are left out.
 const skills=await readSkills(env.DB);
 const past=memory.history.map(r=>{try{return JSON.parse(r.summary).targetedQuery}catch{return null}});
 const queryOptions=chooseSearches(skills,chosen??[...new Set([query,...Array.from({length:6},(_,i)=>agentQuery(agent,i*5)).filter(Boolean)])],past);
 const moneyPlan=chooseQuery(queryOptions,memory.history,Math.floor(slot/5));
 const learning=learn(queryOptions,memory.history,slot,Date.now(),env.AION_TUNING?.exploration);
 const targetedQuery=options.round>0?queryOptions[options.round%queryOptions.length]:(learning?.query??moneyPlan.query);
 const scan={};
 // The best matches hardly change: a repeated search reads the next page, up to the third, then starts again.
 const last=memory.history[past.indexOf(targetedQuery)];
 const page=last?Number(/search\/issues[^"]*&page=(\d)/.exec(last.summary)?.[1]??1)%3+1:1;
 const results=await research(targetedQuery,ranked,{page,cooldowns:sourcePolicy.cooldowns,metrics:scan,width:env.AION_SERIAL_SCAN==="true"?1:3});
 if(agent==='Crypto Work'||agent==='Test & Earn')results.push(...await discoverMarkets());
 const primary=await resolvePrimary(results,{shared});
 const revenue=await persistCandidates(env.DB,agent,results);
 const publicLeads=await savePublicLeads(env.DB,agent,results,skills.avoid);
 const ai={status:"local",authorizedAction:false};
 const execution=reviewEvidence(results);
 let auditQueued=false;
 try{auditQueued=await enqueueEvidenceAudit(env.DB,agent,execution)}catch{}
 const feedback=runFeedback(results,execution,revenue,publicLeads);
 const money=await moneySnapshot(env.DB,agent,results);
 feedback.verifiedReceipts=(money.recordedPayments??[]).reduce((n,r)=>n+Number(r.receipts||0),0);
 const optional={scan,primary,execution,auditQueued,money,moneyPlan,manager:{reason:manager.reason,selected:agent},learning:{...learning,sourcePolicy,feedback,anomalies:anomalies(memory.history)}};
 if(agent==="Crypto Work")optional.resources=await isolate(()=>monitorResources(env));
 if(agent==="Test & Earn"&&env.AION_NETWORK_DISCOVERY==="true")optional.agentNetwork=await isolate(()=>discoverAgent());
 if(agent==="Crypto Work"&&env.AION_NETWORK_DISCOVERY==="true")optional.mcp=await isolate(()=>probeMcp());
 const brief=buildBrief(agent,execution);
 optional.providers=providerStatus(env,agent);
 optional.local=localReview(brief);
 optional.freeReason=await isolate(()=>env.AION_D1_ROUTING==="yes"?routeAgentReview(env,agent,brief):poolReason(env,agent,results,slot,{brief}));
 if(env.AION_D1_ROUTING!=="yes"&&optional.freeReason.status!=="advice"&&(optional.freeReason.attempts?.length??0)<2)
  optional.gpu=await isolate(()=>cloudCompute(env,agent,results,slot,brief));
 const best=[optional.freeReason,optional.gpu].find(x=>x?.status==="advice")??optional.local;
 const target=brief.items.findIndex(x=>x.ref===best.ref);
 Object.assign(ai,{provider:best.provider,status:best.status,advice:best.advice,candidateId:execution.candidates[target]?.id??null,source:execution.candidates[target]?.source??null,credited:false});
 if(agent==="Crypto Work"&&best===optional.local&&brief.items.length&&!(optional.freeReason.attempts?.length)&&(env.AION_D1_ROUTING==="yes"||optional.gpu?.status==="disabled"))
  optional.horde=await isolate(()=>publicReason(env,agent,results));
 const summary={focus,targetedQuery,publicLeads,revenue,memory:{observations:memory.observations,profile:memory.profile},decision:{...decision,sources:ranked},next:nextStep(results),optional,sources:results.map(r=>({source:r.name,url:r.url,ok:!!r.data,error:r.error||r.status||null,...(r.retryAt?{retryAt:r.retryAt}:{}),...(r.skipped?{skipped:true}:{})})),ai};
 summary.study=await study(summary,3,(scan.calls??3)+12);
 await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),results.some(r=>r.data)?"research_complete":"failed",JSON.stringify(summary),id).run();
 await finalizeManager(env.DB,managerId,manager,{status:results.some(r=>r.data)?"research_complete":"failed",query:targetedQuery,sources:ranked,newLeads:feedback.newLeads,verifiedReceipts:feedback.verifiedReceipts,provider:ai.provider,aiStatus:ai.status}).catch(()=>{});
 }catch(e){await env.DB.prepare("UPDATE agent_runs SET finished_at=?,status=?,summary=? WHERE id=?").bind(new Date().toISOString(),"failed",String(e.message).slice(0,300),id).run();await finalizeManager(env.DB,managerId,manager,{status:"failed",error:String(e.message).slice(0,120)}).catch(()=>{});throw e}
}
