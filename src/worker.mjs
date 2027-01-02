import {resetStudioQueue} from "./studio-queue-reset.mjs";
import {productionFocus,studioTurn,spareCreativeDue,productionMediaTurn} from "./studio-focus.mjs";
import {secondaryStatus} from "./secondary-db.mjs";
import {RAPTOR_PATH,makeRaptorHandler} from "./raptor-chat.mjs";
import {configuredProviders as raptorProviders} from "../manager/routes.mjs";
import {reserveProvider as raptorReserve} from "../manager/provider-quota.mjs";
import {account as raptorAccount} from "../manager/accounting.mjs";
import {computeDiagnosticRequest,COMPUTE_PATHS} from "./external-compute.mjs";
import {tursoDiagnosticRequest,TURSO_PATH} from "../functions/api/turso.js";
import {syncTursoArchive} from "../manager/turso-archive.mjs";
import {runStudioMediaDiagnostic} from "./studio-media-providers.mjs";
import {tracksRequest} from "./tracks.mjs";
import {runProviderDiagnostic} from "./provider-diagnostics.mjs";
import {recoverInterruptedRuns} from "./run-recovery.mjs";
import {ensureInternalTasks,drainInternalTasks} from "./internal-tasks.mjs";
import {syncExecutionLessons} from "./execution-lessons.mjs";
import {onRequestGet as infrastructure} from "../functions/api/infrastructure.js";
import {importDocs} from "../manager/documentation.mjs";
import {syncIntegrationKnowledge} from "../manager/integration-knowledge.mjs";
import {observeQuota} from "../manager/quota-observer.mjs";
import {ensureInfrastructure} from "../manager/infrastructure-registry.mjs";
import {scoutCatalog} from "../manager/scout-providers.mjs";
import {syncContracts} from "../manager/provider-contracts.mjs";
import {runFleetWindow} from "./fleet-window.mjs";
import {benchmarkDashboard} from "../manager/benchmark-dashboard.mjs";
import {scheduledCycle} from "../manager/scheduled-runtime.mjs";
import {onRequestGet as bridgeStatus} from "../functions/api/bridge.js";
import {aioncOn,mintVerifiedPayments,currencySnapshot} from "./aionc-mint.mjs";
import {walletSnapshot} from "./wallet-monitor.mjs";
import {radarTick,RADAR_CRON} from "./rewards-radar.mjs";
import {reviewOpportunities} from "./opportunity-eligibility.mjs";
import {plannedFocus,poolsOn,readFocus,workOn} from "./focus.mjs";
import {POOL_CRON} from "./pool-finder.mjs";
import {placesCycle,PLACE_MINUTES} from "./work-places.mjs";
import {scoutJobs,SCOUT_MINUTES} from "./work-scout.mjs";
import {addStory,readStudioControl,studioTick} from "./studio.mjs";
import {modalTick} from "./modal-studio.mjs";
import {runnerRequest,runnerScene,runnerVideo,RUNNER_PATH} from "./studio-runner.mjs";
import {statsRequest,statsTick,STATS_PATH} from "./channel-stats.mjs";
import {youtubeTick} from "./youtube-public.mjs";
import {authDecision} from "./site-honesty.mjs";
import {lineRequest,LINE_PATH} from "./studio-line.mjs";
import {FRAME_PATH,serveFrame,clipTick} from "./agnes.mjs";
import {releaseRequest,releaseTick,serveVideo,RELEASE_PATH,VIDEO_PATH} from "./studio-release.mjs";
import {onRequestGet as studio,onRequestPost as studioIdea,onControlGet as studioControl,onControlPost as chooseStudioControl} from "../functions/api/studio.js";
import {techRound,MODEL_MINUTE,SERVICE_MINUTE} from "./tech-scout.mjs";
import {onRequestGet as focus,onRequestPost as chooseFocus} from "../functions/api/focus.js";
import {onRequestPost as choosePool} from "../functions/api/pools.js";
import {onRequestGet as sites,onRequestPost as checkSite} from "../functions/api/sites.js";
import {onRequestPost as chooseOpportunity} from "../functions/api/opportunities.js";
import {onRequestPost as chooseMinimum} from "../functions/api/minimum.js";
import {onRequestGet as roadmap} from "../functions/api/roadmap.js";
import {metered,nearLimit,paidBudgetSnapshot} from "./usage-meter.mjs";
import {learnSkills} from "./shared-skills.mjs";
import {updatePlan} from "./day-plan.mjs";
import {dailyReview} from "./system-review.mjs";
import {selfCare,readControls,CARE_MINUTE} from "./self-care.mjs";
import {executorTick,EXECUTOR_CRON} from "./work-executor.mjs";
import {moltTick} from "./moltjobs.mjs";
import {claimTick} from "./address-claim.mjs";
import {paidSiteCheck,confirmSales,PAID_PATH} from "./paid-api.mjs";
import {onRequestGet as localEngines,onRequestPost as localJob} from "../functions/api/local-jobs.js";
import {tick} from "./scheduler.mjs";
import {aioncSiteCheck,CHECK_PATH} from "./aionc-check.mjs";
import {onRequestGet as status} from "../functions/api/status.js";
import {onRequestGet as growth} from "../functions/api/growth.js";
import {onRequestGet as health} from "../functions/api/health.js";
import {controlPanelRequest,importQueueTick,CONTROL_PATH,IMPORT_PATH,IMPORT_PART_PATH,ENGINE25D_PATH,ENGINE_LIVE_PATH} from "./control-panel.mjs";
import {alwaysOnTick} from "./engine-alwayson.mjs";
// Three times an hour one pool round gives way: at minute 9 for the lessons and the plan of the day, at minute 26 for
// AION's care of itself, at minute 39 for the daily review.
export const LEARNING_MINUTE=9,REVIEW_MINUTE=39,TURSO_MINUTE=18;
// Every agent session works for at least a minute, so two never start together: the main one at minute 0 of five, the pool
// rounds at 2 and 4, where the second one ends before the next main session begins to study. The checks the sessions leave behind run in between, with queries of their own.
const raptorRequest=makeRaptorHandler({configured:raptorProviders,reserve:raptorReserve,account:raptorAccount,createStory:addStory});
export const POOL_MINUTES=[2,4],TASK_MINUTE=1,STUDIO_MINUTE=2;
const minuteOf=c=>c.cron===POOL_CRON?Math.floor(c.scheduledTime/60000)%60:null;
// The fifth and last cron of the free plan: a sixth would make the deployment fail.
export const MANAGER_CRON="4-59/5 * * * *";
const COUNTED=["ai_infrastructure","ai_provider_limits","ai_provider_backoff","ai_daily_costs","ai_daily_usage","ai_quota_observations","ai_observation_base","ai_integration_knowledge","ai_documentation","provider_quota"];
export async function learningHour(env,now){
 if(env.AION_D1_ROUTING==="yes"){
  // Tables and catalogue only need an occasional look: they used to take fourteen queries of every five-minute run.
  try{await ensureInfrastructure(env.DB);await syncContracts(env.DB)}catch{console.warn("infrastructure_init_failed")}
  try{await importDocs(env.DB,env.AION_PROVIDER_OPENAPI,now)}catch{console.warn("documentation_import_failed")}
  try{await syncIntegrationKnowledge(env.DB,now)}catch{console.warn("catalog_sync_failed")}
 }
 try{await ensureInternalTasks(env.DB)}catch{console.warn("task_queue_init_failed")}
 if(env.AION_PAUSED==="true")return;
 // Once a day the database counts its rows again: with old figures it reads whole tables of the engines.
 if(new Date(now).getUTCHours()===3)try{await env.DB.batch(COUNTED.map(t=>env.DB.prepare("ANALYZE "+t)))}catch{console.warn("statistics_failed")}
 try{await learnSkills(env.DB,now)}catch{console.warn("skills_failed")}
 try{await syncExecutionLessons(env,now)}catch{console.warn("execution_lessons_failed")}
 try{await updatePlan(env.DB,plannedFocus(await readFocus(env.DB),env),now)}catch{console.warn("day_plan_failed")}
}
const JOBS={[POOL_CRON]:"pools",[EXECUTOR_CRON]:"executor",[RADAR_CRON]:"radar",[MANAGER_CRON]:"manager"};
const worker={async scheduled(controller,env){
 // Master's pause from the dashboard works like the Worker's own setting, for every clock.
 // Paid-plan D1 budget gate applies to every scheduled workload, including manager and studio.
 if(env.AION_CLOUDFLARE_PLAN==="paid"&&await nearLimit(env.DB,controller.scheduledTime,.8,"paid")){
  console.warn("budget_guard_workloads_paused");return;
 }
 // Nuovo obiettivo: solo video diretti. Il controllo viene prima di ogni lettura legacy:
 // gli orologi non chiamano più IA di testo, ricerca, diagnostica o percorsi secondari
 // (Hugging Face e simili partono solo a mano, con le combo). Resta solo consegna e statistiche.
 if(env.AION_DIRECT_VIDEO_ONLY==="true"){
  if(env.AION_PAUSED==="true")return;
  try{const f=await env.DB.prepare("SELECT focus FROM agent_focus WHERE id=1").first();
   if(f?.focus==="paused")return}catch{}
  if(controller.cron===EXECUTOR_CRON){
   try{await youtubeTick(env,{now:controller.scheduledTime})}catch(e){console.warn("youtube_public_failed",String(e?.message).slice(0,120))}
   // Always-on gratuito: watchdog coda motore + render cloud dei job leggeri, ogni 5 minuti.
   try{const ao=await alwaysOnTick(env,controller.scheduledTime);if(ao.did!=="watchdog")console.log("engine_alwayson",JSON.stringify(ao))}catch(e){console.warn("engine_alwayson_failed",String(e?.message).slice(0,120))}
   let sent;try{sent=await releaseTick(env,{now:controller.scheduledTime})}catch(e){console.warn("release_failed",String(e?.message).slice(0,120))}
   if(sent?.did==="nothing")try{sent=await importQueueTick(env,{now:controller.scheduledTime})}
    catch(e){console.warn("import_queue_failed",String(e?.message).slice(0,120))}
   if(sent?.did==="nothing")try{await statsTick(env,{now:controller.scheduledTime})}catch(e){console.warn("channel_stats_failed",String(e?.message).slice(0,120))}
  }
  return;
 }
 const {focus:chosen,tuning,models}=await readControls(env.DB,controller.scheduledTime);
 env={...env,AION_TUNING:tuning,AION_FREE_MODELS:models};
 if(chosen==="paused")env={...env,AION_PAUSED:"true"};
 // Production owns the minute clock. Only the focused project, delivery,
 // provider diagnostics and essential maintenance may run in this mode.
 if(chosen==="all"&&env.AION_D1_ROUTING==="yes"&&env.AION_STUDIO!=="false"&&(await readStudioControl(env.DB)).mode==="production"){
  if(env.AION_PAUSED==="true"||env.AION_CLOUDFLARE_PLAN!=="paid"&&await nearLimit(env.DB,controller.scheduledTime))return;
  const now=controller.scheduledTime;
  // All production clocks share one lease. Diagnostics cannot race a live turn.
  await env.DB.prepare("CREATE TABLE IF NOT EXISTS aion_production_lock (id INTEGER PRIMARY KEY, owner TEXT NOT NULL, expires INTEGER NOT NULL)").run();
  const owner=crypto.randomUUID(),acquired=await env.DB.prepare("INSERT INTO aion_production_lock(id,owner,expires) VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET owner=excluded.owner,expires=excluded.expires WHERE aion_production_lock.expires<=?").bind(owner,Date.now()+900000,Date.now()).run();
  if(acquired.meta?.changes!==1)return;
  try{
   const reset=await resetStudioQueue(env.DB,env.AION_STUDIO_QUEUE_RESET,Date.now());
   if(reset.status==="busy"||reset.status==="reset"){console.log("studio_queue_reset",JSON.stringify(reset));return;}
   if(controller.cron===POOL_CRON){
    const project=await productionFocus(env.DB);
    if(!project){await studioTick(env,{idle:false});return;}
    const legacy=project.stage==="draw"&&(/^horde_403.*Timeout/i.test(project.error??"")||project.error==="daily_images_used"&&(env.HF_TOKEN||env.AION_HORDE_ENABLED==="true"));
    const due=!(project.busy_until>Date.now())&&(legacy||project.stage==="between_episodes"||project.next_at<=now);
    if(project.busy_until>Date.now())return;
    if(["draw","move","render","ready"].includes(project.stage)&&await productionMediaTurn(project,due,{
     studio:()=>studioTick(env,{idle:false}),clip:()=>clipTick(env,{now}),modal:()=>modalTick(env,{now})
    }))return;
    if(due&&["plan","between_episodes","idea","script","board","sound","edit","meta","move"].includes(project.stage)){
     const step=await studioTick(env,{idle:false});
     if(step.did!=="nothing")return;
    }
    // When the current phase cannot work yet, verify only infrastructure;
    // never start a second creative task merely to increase the counter.
    if(["draw","move","render","ready"].includes(project.stage))await runStudioMediaDiagnostic(env);
    else await runProviderDiagnostic(env);
    return;
   }
   if(controller.cron===EXECUTOR_CRON){try{await youtubeTick(env,{now})}catch(e){console.warn("youtube_public_failed",String(e?.message).slice(0,120))}const sent=await releaseTick(env,{now});if(sent?.did==="nothing")await statsTick(env,{now});return}
   if(controller.cron===MANAGER_CRON){if(Math.floor(now/60000)%10===4)await observeQuota(env,now).catch(()=>{});else await runProviderDiagnostic(env);return;}
   if(controller.cron===RADAR_CRON){await runStudioMediaDiagnostic(env);return;}
  }catch(e){console.warn("production_turn_failed",String(e?.message??e).slice(0,120));}
  finally{await env.DB.prepare("DELETE FROM aion_production_lock WHERE id=1 AND owner=?").bind(owner).run();}
  return;
 }
 // Free pools are searched again and again: one agent at a time, in turn. "All tasks" includes them.
 // They have their own cron because D1 allows few queries per run.
 if(controller.cron===POOL_CRON){
  if(minuteOf(controller)===LEARNING_MINUTE)return learningHour(env,controller.scheduledTime);
  if(minuteOf(controller)===CARE_MINUTE){try{await selfCare(env,controller.scheduledTime)}catch{console.warn("self_care_failed")}return}
  if(minuteOf(controller)===REVIEW_MINUTE){try{await dailyReview(env,controller.scheduledTime)}catch{console.warn("daily_review_failed")}return}
  if(minuteOf(controller)%5===TASK_MINUTE&&!SCOUT_MINUTES.includes(minuteOf(controller))&&minuteOf(controller)!==SERVICE_MINUTE){try{await drainInternalTasks(env)}catch{console.warn("task_queue_drain_failed")}return}
  if(env.AION_PAUSED==="true"||(env.AION_CLOUDFLARE_PLAN!=="paid"&&await nearLimit(env.DB,controller.scheduledTime)))return;
  let project=env.AION_D1_ROUTING==="yes"&&env.AION_STUDIO!=="false"&&chosen==="all"?await productionFocus(env.DB):null;
  if(project&&["paused","learning"].includes((await readStudioControl(env.DB)).mode))project=null;
  // Give the studio a dedicated turn: no media polling or unrelated work can spend
  // its 50-query allowance before a multi-act draft starts. Other minutes service the media queues.
  if((studioTurn(project,minuteOf(controller),controller.scheduledTime,env.AION_STUDIO_FAST_LANE!=="false")||(project&&minuteOf(controller)%2===0&&await spareCreativeDue(env.DB,project,controller.scheduledTime)))&&env.AION_STUDIO!=="false"&&env.AION_D1_ROUTING==="yes"){
   try{await studioTick(env,{idle:false});return}
   catch(e){console.warn("studio_failed",String(e?.message).slice(0,120));return}
  }
  // Scenes left to Agnes AI: one short question a minute, only while there are any.
  try{if((await readStudioControl(env.DB)).mode!=="paused")await clipTick(env,{now:controller.scheduledTime})}catch(e){console.warn("clip_failed",String(e?.message).slice(0,120))}
  // Voices, 2.5D scenes and editing on Modal: AION starts one job at a time, within the month's cap.
  try{await modalTick(env,{now:controller.scheduledTime})}catch(e){console.warn("modal_failed",String(e?.message).slice(0,120))}
  // An unused turn of the existing minute clock: no sixth cron, no competition with training.
  if(minuteOf(controller)===TURSO_MINUTE&&env.AION_TURSO_URL&&env.AION_TURSO_TOKEN){try{await syncTursoArchive(env,{now:controller.scheduledTime})}catch{console.warn("turso_archive_failed")}return}
  // With all tasks selected, finish the active production instead of starting
  // unrelated searches. Explicit pool/paid-work focus keeps its requested meaning.
  if(project)return;
  // Twice an hour the Technology Scout works, whatever the task: once on new free models, once on free services.
  const tech={[MODEL_MINUTE]:"models",[SERVICE_MINUTE]:"services"}[minuteOf(controller)];
  if(tech){try{await techRound(env,tech,controller.scheduledTime)}catch{console.warn("tech_scout_failed")}return}
  // Four times an hour the run looks for places that pay agents for work, unless only pools were asked for.
  if(workOn(env)&&PLACE_MINUTES.includes(minuteOf(controller))&&chosen!=="pools"){try{await placesCycle(env,{now:controller.scheduledTime})}catch{console.warn("work_places_failed")}return}
  // Four other times it reads which of those places have paid jobs open now.
  if(workOn(env)&&SCOUT_MINUTES.includes(minuteOf(controller))&&chosen!=="pools"){try{await scoutJobs(env.DB,{now:controller.scheduledTime})}catch{console.warn("work_scout_failed")}return}
  // If no project was active, preserve the normal scheduler and idle training.
  if(minuteOf(controller)%5===STUDIO_MINUTE&&env.AION_STUDIO!=="false")try{
   if((await studioTick(env,{idle:!poolsOn(env)||Math.floor(minuteOf(controller)/5)%3===0})).did!=="nothing")return;
  }catch(e){console.warn("studio_failed",String(e?.message).slice(0,120));return}
  if(!poolsOn(env)||chosen==="paid_work"||!POOL_MINUTES.includes(minuteOf(controller)%5))return;
  const k=(Math.floor(controller.scheduledTime/300000)*2+POOL_MINUTES.indexOf(minuteOf(controller)%5))%5;
  try{await tick(env,controller.scheduledTime,{agentIndex:k,runKey:"pools-"+k,focus:"pools",...(minuteOf(controller)%5===4?{latest:70000}:{})})}catch{console.warn("pool_round_failed")}
  return;
 }
 // The engines' manager has a run of its own: together with a search it needed more queries than one run may use.
 if(controller.cron===MANAGER_CRON){if(env.AION_SCHEDULER_ENABLED==="yes")await scheduledCycle({...env,AION_DB:env.DB},controller.scheduledTime);return}
 if(controller.cron===EXECUTOR_CRON){
 try{await youtubeTick(env,{now:controller.scheduledTime})}catch(e){console.warn("youtube_public_failed",String(e?.message).slice(0,120))}
 // Episodes approved by Master go out first, one step at a time.
 let sent;
 try{sent=await releaseTick(env,{now:controller.scheduledTime})}catch(e){console.warn("release_failed",String(e?.message).slice(0,120))}
 // The figures of the channels are read when no video is on its way.
 if(sent?.did==="nothing")try{await statsTick(env,{now:controller.scheduledTime})}catch(e){console.warn("channel_stats_failed",String(e?.message).slice(0,120))}
 let heavy=false;
 try{heavy=(await moltTick(env,{now:controller.scheduledTime})).heavy}catch{console.warn("moltjobs_failed")}
 // Four times an hour a page that asks only for an address is judged, and used if it passes every check.
 if(!heavy&&Math.floor(controller.scheduledTime/60000)%15===3)try{await claimTick(env,{now:controller.scheduledTime})}catch{console.warn("address_claim_failed")}
 // A run that asked the engines to solve a job has used its queries: the other platform waits for the next one.
 if(heavy)return;
 try{await executorTick(env,{now:controller.scheduledTime})}catch{console.warn("work_executor_failed")}try{await confirmSales(env,{now:controller.scheduledTime})}catch{console.warn("sales_check_failed")}return}
 if(controller.cron===RADAR_CRON){
 // A protected media slot on two of every three radar turns; the remaining turn is reserved for text checks.
 if(env.AION_D1_ROUTING==="yes"&&env.AION_STUDIO!=="false"&&Math.floor(controller.scheduledTime/60000)%15!==12){
  try{const media=await runStudioMediaDiagnostic(env);if(!["disabled","no_due_media"].includes(media.state))return}catch{console.warn("studio_media_diagnostic_failed")}
 }
 try{if(workOn(env)||poolsOn(env))await radarTick(env,controller.scheduledTime)}finally{
 // Runs with the lighter cron: the main one already uses most of its D1 queries.
 try{if(workOn(env)||poolsOn(env))await reviewOpportunities(env,{now:controller.scheduledTime})}catch{console.warn("eligibility_review_failed")}
 // The checks of the engines run here too: with many engines on, they took the search over the limit.
 if(env.AION_D1_ROUTING==="yes"){
 try{await observeQuota(env,controller.scheduledTime)}catch{console.warn("quota_observation_failed")}
 try{const result=await runProviderDiagnostic(env);if(result.status==="no_due_diagnostic"&&(env.DB.used?.queries??0)<22)await runStudioMediaDiagnostic(env)}catch{console.warn("provider_or_media_diagnostic_failed")}
 }
 }return}
 try{await recoverInterruptedRuns(env.DB)}catch{console.warn("run_recovery_failed")}
 // Near a daily limit only the searches stop: queued checks, deliveries and payments go on.
 if(chosen==="all"&&env.AION_D1_ROUTING==="yes"&&env.AION_STUDIO!=="false"){
  const control=await readStudioControl(env.DB);
  if(!["learning","paused"].includes(control.mode)&&await productionFocus(env.DB)){if(aioncOn(env))await mintVerifiedPayments(env.DB);return;}
 }
 if(env.AION_CLOUDFLARE_PLAN!=="paid"&&await nearLimit(env.DB,controller.scheduledTime))console.warn("daily_limit_near");else if(env.AION_FLEET_WINDOW==="true"&&env.AION_PAUSED!=="true")await runFleetWindow(env,controller.scheduledTime,tick);else await tick(env,controller.scheduledTime);
 if(aioncOn(env))await mintVerifiedPayments(env.DB)},async fetch(request,env,ctx){
 const path=new URL(request.url).pathname;
 if(path==="/api/autonomous-work"){
  const headers={"Cache-Control":"no-store"};
  if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
  if(request.method!=="GET")return Response.json({error:"Method not allowed"},{status:405,headers});
  try{
   const exists=await env.DB.prepare("SELECT name FROM sqlite_master WHERE type=\x27table\x27 AND name=\x27ai_idle_work\x27").first();
   if(!exists)return Response.json({status:"not_initialized",counts:[],recent:[]},{headers});
   const counts=await env.DB.prepare("SELECT status,COUNT(*) AS total FROM ai_idle_work GROUP BY status").all();
   const recent=await env.DB.prepare("SELECT slot,task,status,result,created_at FROM ai_idle_work ORDER BY created_at DESC LIMIT 20").all();
   return Response.json({status:"initialized",counts:counts.results,recent:recent.results},{headers});
  }catch{return Response.json({error:"Backend unavailable"},{status:503,headers});}
 }
 if(path==="/api/benchmarks"){
  const headers={"Cache-Control":"no-store"};
  if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
  if(request.method!=="GET")return Response.json({error:"Method not allowed"},{status:405,headers});
  try{return Response.json(await benchmarkDashboard(env.DB),{headers});}catch{return Response.json({error:"Backend unavailable"},{status:503,headers});}
 }
 if(path.startsWith("/api/")){
 if([CONTROL_PATH,IMPORT_PATH,IMPORT_PART_PATH,ENGINE25D_PATH,ENGINE_LIVE_PATH].includes(path))return controlPanelRequest({env,request});
 if(path===RAPTOR_PATH)return raptorRequest({env,request});
 if(path===TURSO_PATH)return tursoDiagnosticRequest({env,request});
 if(COMPUTE_PATHS.includes(path))return computeDiagnosticRequest({env,request});
 if(path===RUNNER_PATH&&request.method==="POST")return runnerRequest({env,request});
 if(path===RUNNER_PATH+"/video"&&request.method==="PUT")return runnerVideo({env,request});
 if(path===RUNNER_PATH+"/scene"&&["GET","PUT"].includes(request.method)||path===RUNNER_PATH+"/clip"&&request.method==="PUT")return runnerScene({env,request});
 if(path===RELEASE_PATH&&["GET","POST"].includes(request.method))try{return await releaseRequest({env,request})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 if(path===STATS_PATH&&request.method==="GET")try{return await statsRequest({env,request})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 if(path===LINE_PATH&&request.method==="GET")try{return await lineRequest({env,request})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 if(path==="/api/studio/control"&&request.method==="POST")return chooseStudioControl({env,request});
 if(path==="/api/tracks"&&["GET","POST"].includes(request.method))try{return await tracksRequest({env,request})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 if(path==="/api/studio"&&request.method==="POST")return studioIdea({env,request});
 if(path==="/api/focus"&&request.method==="POST")return chooseFocus({env,request});
 if(path==="/api/pools"&&request.method==="POST")return choosePool({env,request});
 if(path==="/api/sites"&&request.method==="POST")return checkSite({env,request});
 if(path===CHECK_PATH&&request.method==="POST"){if(!aioncOn(env))return Response.json({error:"paused"},{status:404,headers:{"Cache-Control":"no-store"}});try{return await aioncSiteCheck({env,request})}catch{return Response.json({error:"Backend unavailable"},{status:503})}}
 if(path==="/api/minimum"&&request.method==="POST")return chooseMinimum({env,request});
 if(path==="/api/opportunities"&&request.method==="POST")return chooseOpportunity({env,request});
 if(path==="/api/local-jobs"&&request.method==="POST")return localJob({env,request});
 if(request.method!=="GET")return new Response("Method not allowed",{status:405});
 const handler=path==="/api/infrastructure"?infrastructure:path==="/api/aionc"?async ({env})=>Response.json({...await currencySnapshot(env.DB),paused:!aioncOn(env)},{headers:{"Cache-Control":"no-store"}}):path==="/api/status"?status:path==="/api/growth"?growth:path==="/api/studio/control"?studioControl:path==="/api/studio"?studio:path==="/api/roadmap"?roadmap:path==="/api/focus"?focus:path==="/api/sites"?sites:path==="/api/local-jobs"?localEngines:path==="/api/health"?health:path==="/api/bridge"?args=>bridgeStatus({...args,env:{...args.env,AION_DB:args.env.DB}}):path==="/api/wallets"?async ({env})=>Response.json(await walletSnapshot(env),{headers:{"Cache-Control":"no-store"}}):null;
 if(path===PAID_PATH)return paidSiteCheck({env,request});
 if(!handler)return new Response("Not found",{status:404});
 // Do not expose operational telemetry until authentication is configured.
 if(path==="/api/status"||path==="/api/wallets"||path==="/api/aionc"){
 const token=env.AION_VIEW_TOKEN;
 if(!token||request.headers.get("Authorization")!=="Bearer "+token)return new Response("Unauthorized",{status:401,headers:{"Cache-Control":"no-store"}});
 }
 try{return await handler({request,env,waitUntil:ctx.waitUntil.bind(ctx)})}catch{return Response.json({error:"Backend unavailable"},{status:503})}
 }
 return env.ASSETS.fetch(request);
}};
// Expand non-secret provider settings before any routing or budget checks.
export function expandProviderConfig(env){
 const config=env.AION_PROVIDER_CONFIG;
 if(!config||typeof config!=="object"||Array.isArray(config))return env;
 const defaults={};
 for(const [key,value] of Object.entries(config))if((/^AION_[A-Z0-9_]+_(MODEL|FREE_VERIFIED|ZERO_SPEND)$/.test(key)||["AION_SVARA_ACCOUNT_PREFLIGHT","AION_SVARA_FREE_LOTS_ONLY","AION_SOGNI_FREE_ONLY","AION_HORDE_ENABLED","AION_PIXELSTER_ENABLED","AION_GROQ_ENABLED","AION_PUBLIC_MODEL_RETEST"].includes(key))&&typeof value==="string")defaults[key]=value;
 return {...defaults,...env};
}
// Paid Workers AI stays fail-closed until account-level neuron telemetry is integrated.
function safeAI(env){
 if(env.AION_CLOUDFLARE_PLAN!=="paid")return env;
 return {...env,AI:undefined,AION_AI_ENABLED:"false",AION_CF_FREE_VERIFIED:"false"};
}
export default {
 scheduled(controller,env){
  env=safeAI(expandProviderConfig(env));
  const special={[LEARNING_MINUTE]:"learning",[REVIEW_MINUTE]:"review",[CARE_MINUTE]:"care"}[minuteOf(controller)];
  return metered(env,special??JOBS[controller.cron]??"agents",counted=>worker.scheduled(controller,counted),controller.scheduledTime);
 },
 async fetch(request,env,ctx){
  env=safeAI(expandProviderConfig(env));
  const path=new URL(request.url).pathname,paid=env.AION_CLOUDFLARE_PLAN==="paid";
  if(path==="/api/database"&&request.method==="GET"){
   const headers={"Cache-Control":"no-store"};
   if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return new Response("Unauthorized",{status:401,headers});
   return Response.json(await secondaryStatus(env),{headers});
  }
  // The address of a video carries its own signature and needs no database.
  if(path.startsWith(VIDEO_PATH))return serveVideo({env,request});
  if(path.startsWith(FRAME_PATH))return serveFrame({env,request});
  // Authenticated configuration-only inspection remains available during a budget pause.
  if(path==="/api/provider-catalog"){
   const headers={"Cache-Control":"no-store"};
   if(request.method!=="GET")return Response.json({error:"Method not allowed"},{status:405,headers});
   if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
   return Response.json(scoutCatalog(env),{headers});
  }
  if(path==="/api/budget"){
   const headers={"Cache-Control":"no-store"};
   if(request.method!=="GET")return Response.json({error:"Method not allowed"},{status:405,headers});
   if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return Response.json({error:"Unauthorized"},{status:401,headers});
   return Response.json(paid?await paidBudgetSnapshot(env.DB):{plan:"free",paused:null,reasons:["paid_mode_not_enabled"]},{headers});
  }
  // An unauthenticated liveness check must not consume D1 operations on Paid.
  if(paid&&path==="/api/health")return Response.json({service:"aion-control",release:"studio-operations-v29",database:"not_checked",taskQueue:"not_checked",timestamp:new Date().toISOString()},{headers:{"Cache-Control":"no-store"}});
  if(!path.startsWith("/api/")||path==="/api/health")return worker.fetch(request,env,ctx);
  // Reject unauthorized manual diagnostics before the budget gate touches the database, on either plan.
  // Runner locale: ENGINE_RUNNER_TOKEN passa solo su engine/import/live (azioni verificate in control-panel).
  if((path==="/api/autonomous-work"||path==="/api/benchmarks"||path===RAPTOR_PATH||path===TURSO_PATH||COMPUTE_PATHS.includes(path)||[CONTROL_PATH,IMPORT_PATH,IMPORT_PART_PATH,ENGINE25D_PATH,ENGINE_LIVE_PATH].includes(path))&&!([ENGINE_LIVE_PATH,ENGINE25D_PATH,IMPORT_PATH,IMPORT_PART_PATH].includes(path)&&request.method!=="GET"&&!!env.ENGINE_RUNNER_TOKEN&&request.headers.get("Authorization")==="Bearer "+env.ENGINE_RUNNER_TOKEN)&&(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN))return Response.json({error:"Unauthorized"},{status:401,headers:{"Cache-Control":"no-store"}});
  // Reject known unauthenticated dashboard routes before touching the database.
  // Auth prima di D1 su entrambi i piani (site-honesty authDecision): niente scritture usage per richieste non autenticate.
  // Esenti solo rotte con auth propria: paid site-check, aionc-check, runner studio (pass propria).
  if(![PAID_PATH,CHECK_PATH,RUNNER_PATH,RUNNER_PATH+"/video",RUNNER_PATH+"/scene",RUNNER_PATH+"/clip"].includes(path)){
   const gate=authDecision({path,method:request.method,authorization:request.headers.get("Authorization"),viewToken:env.AION_VIEW_TOKEN||null,runnerToken:env.ENGINE_RUNNER_TOKEN||null});
   if(!gate.allow)return Response.json({error:"Unauthorized"},{status:401,headers:{"Cache-Control":"no-store"}});
  }
  return metered(env,"dashboard",async counted=>{
   if(paid){
    const b=await paidBudgetSnapshot(counted.DB);
    if(b.paused){
     // A paused or unauthenticated endpoint must not create one accounting write per rejected request.
     if(counted.DB?.used)counted.DB.used.skipSave=true;
     return Response.json({error:"budget_guard_paused",reasons:b.reasons},{status:503,headers:{"Cache-Control":"no-store"}});
    }
   }
   return worker.fetch(request,counted,ctx);
  });
 }
};

