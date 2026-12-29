import {internalTaskSnapshot} from "../../src/internal-tasks.mjs";
import {reviewSnapshot} from "../../src/opportunity-eligibility.mjs";
import {readMinimums} from "../../src/opportunity-value.mjs";
import {focusState,poolsOn,workOn} from "../../src/focus.mjs";
import {poolSnapshot} from "../../src/pool-finder.mjs";
import {placesSnapshot} from "../../src/work-places.mjs";
import {ordersSnapshot} from "../../src/work-executor.mjs";
import {moltSnapshot} from "../../src/moltjobs.mjs";
import {claimSnapshot} from "../../src/address-claim.mjs";
import {techSnapshot} from "../../src/tech-scout.mjs";
import {workSnapshot} from "../../src/work-memory.mjs";
// Public receiving addresses that Master confirmed, so the dashboard can offer them to copy. Read only.
const receiving=env=>Object.fromEntries([["evm",env.AION_EVM_ADDRESS,/^0x[0-9a-f]{40}$/i],["solana",env.AION_SOL_ADDRESS,/^[1-9A-HJ-NP-Za-km-z]{32,44}$/],["dogecoin",env.AION_DOGE_ADDRESS,/^D[1-9A-HJ-NP-Za-km-z]{33}$/]].filter(([,v,ok])=>ok.test(v??"")).map(x=>x.slice(0,2)));
const day=86400000;
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 // Guard this handler itself as it can also be deployed as a Pages Function.
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return new Response("Unauthorized",{status:401,headers});
 if(!env.DB) return Response.json({verifiedPayments:null,message:"Database D1 non collegato.",agentsConfigured:5},{headers});
 try {
 const full=request && new URL(request.url).searchParams.get("view")==="dashboard";
 // An open page already has the older cycles: it asks only for those after "since", so D1 reads stay low.
 const asked=Date.parse(new URL(request.url).searchParams.get("since")??""),dayAgo=Date.now()-day;
 const partial=asked>dayAgo,since=new Date(partial?asked:dayAgo).toISOString();
 const [payments, runs, opportunities, tasks, totals, recent, history, proof, radar, manager, resources, workMemory,internalTasks,reviews,focus,pools,orders,places,molt,minimums,claims,tech]=await Promise.all([
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments GROUP BY currency").all(),
 env.DB.prepare("SELECT agent, status, started_at, finished_at, summary FROM agent_runs WHERE agent NOT IN ('Free Rewards Radar','AION Manager') ORDER BY started_at DESC LIMIT 25").all(),
 env.DB.prepare("SELECT status, COUNT(*) AS count FROM opportunities GROUP BY status").all(),
 env.DB.prepare("SELECT t.*,o.agent,o.title FROM task_telemetry t JOIN opportunities o ON o.id=t.task_id ORDER BY t.last_update_at DESC LIMIT 50").all(),
 env.DB.prepare("SELECT stage,currency,currency_decimals,COUNT(*) AS count,SUM(reward_minor) AS reward_minor,SUM(cost_minor) AS cost_minor FROM task_telemetry GROUP BY stage,currency,currency_decimals").all(),
 full && env.DB.prepare("SELECT agent,title,status,source_url,created_at FROM opportunities ORDER BY created_at DESC LIMIT 200").all(),
 full && env.DB.prepare(`SELECT agent,status,started_at,finished_at,CASE WHEN json_valid(summary) THEN json_extract(summary,'$.study.craft') END craft FROM agent_runs
 WHERE started_at >= ?
 AND agent IN ('Crypto Work','Node & Network','Dust & Rewards','Test & Earn','Survey Agent')
 ORDER BY started_at DESC LIMIT 2500`).bind(since).all(),
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments WHERE amount_minor>0 AND length(evidence_ref)>0 AND length(verified_at)>0 GROUP BY currency").all(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? ORDER BY started_at DESC LIMIT 12").bind("Free Rewards Radar").all(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? ORDER BY started_at DESC LIMIT 1").bind("AION Manager").first(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? AND status='research_complete' ORDER BY started_at DESC LIMIT 1").bind("Resource Manager").first(),
 workSnapshot(env.DB),full&&internalTaskSnapshot(env.DB),full&&reviewSnapshot(env.DB),full&&focusState(env.DB),full&&poolSnapshot(env.DB),full&&ordersSnapshot(env.DB,env),full&&placesSnapshot(env.DB),full&&moltSnapshot(env.DB,env),full&&readMinimums(env.DB),full&&claimSnapshot(env.DB,env),full&&techSnapshot(env.DB)
 ]);
 return Response.json({...(full?{asOf:new Date().toISOString(),recent:recent.results,history:history.results,historySince:partial?since:null,addresses:receiving(env),proof:proof.results,radar:radar.results,manager,resources,internalTasks,reviews,focus:focus&&{...focus,poolSearch:poolsOn(env),workSearch:workOn(env)},pools,orders,places,molt,minimums,claims,tech}:{}),workMemory,paymentVerification:"ledger_evidence_reference_not_live_chain_check",verifiedPayments:proof.results.length?proof.results.map(p=>p.currency+" "+p.total_minor+" unità minime").join(" / "):"Nessun pagamento con riferimento e data di verifica",message:"Registro D1 raggiungibile. "+runs.results.length+" esecuzioni recenti registrate.",tasks:tasks.results,totals:totals.results,runs:runs.results,opportunities:opportunities.results,payments:payments.results,agentsConfigured:5},{headers});
 }catch{return Response.json({verifiedPayments:null,message:"Registro non disponibile."},{status:503,headers});}
}

