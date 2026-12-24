import {internalTaskSnapshot} from "../../src/internal-tasks.mjs";
import {reviewSnapshot} from "../../src/opportunity-eligibility.mjs";
import {focusState} from "../../src/focus.mjs";
import {poolSnapshot} from "../../src/pool-finder.mjs";
import {ordersSnapshot} from "../../src/work-executor.mjs";
import {workSnapshot} from "../../src/work-memory.mjs";
export async function onRequestGet({env,request}) {
 const headers={"Cache-Control":"no-store"};
 // Guard this handler itself as it can also be deployed as a Pages Function.
 if(!env.AION_VIEW_TOKEN||request?.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return new Response("Unauthorized",{status:401,headers});
 if(!env.DB) return Response.json({verifiedPayments:null,message:"Database D1 non collegato.",agentsConfigured:5},{headers});
 try {
 const full=request && new URL(request.url).searchParams.get("view")==="dashboard";
 const [payments, runs, opportunities, tasks, totals, recent, history, proof, radar, manager, resources, workMemory,internalTasks,reviews,focus,pools,orders]=await Promise.all([
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments GROUP BY currency").all(),
 env.DB.prepare("SELECT agent, status, started_at, finished_at, summary FROM agent_runs WHERE agent NOT IN ('Free Rewards Radar','AION Manager') ORDER BY started_at DESC LIMIT 25").all(),
 env.DB.prepare("SELECT status, COUNT(*) AS count FROM opportunities GROUP BY status").all(),
 env.DB.prepare("SELECT t.*,o.agent,o.title FROM task_telemetry t JOIN opportunities o ON o.id=t.task_id ORDER BY t.last_update_at DESC LIMIT 50").all(),
 env.DB.prepare("SELECT stage,currency,currency_decimals,COUNT(*) AS count,SUM(reward_minor) AS reward_minor,SUM(cost_minor) AS cost_minor FROM task_telemetry GROUP BY stage,currency,currency_decimals").all(),
 full && env.DB.prepare("SELECT agent,title,status,source_url,created_at FROM opportunities ORDER BY created_at DESC LIMIT 200").all(),
 full && env.DB.prepare(`SELECT agent,status,started_at,finished_at FROM agent_runs
 WHERE started_at >= strftime('%Y-%m-%dT%H:%M:%fZ','now','-24 hours')
 AND agent IN ('Crypto Work','Node & Network','Dust & Rewards','Test & Earn','Survey Agent')
 ORDER BY started_at DESC LIMIT 1000`).all(),
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments WHERE amount_minor>0 AND length(evidence_ref)>0 AND length(verified_at)>0 GROUP BY currency").all(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? ORDER BY started_at DESC LIMIT 12").bind("Free Rewards Radar").all(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? ORDER BY started_at DESC LIMIT 1").bind("AION Manager").first(),
 full && env.DB.prepare("SELECT agent,status,started_at,finished_at,summary FROM agent_runs WHERE agent=? AND status='research_complete' ORDER BY started_at DESC LIMIT 1").bind("Resource Manager").first(),
 workSnapshot(env.DB),full&&internalTaskSnapshot(env.DB),full&&reviewSnapshot(env.DB),full&&focusState(env.DB),full&&poolSnapshot(env.DB),full&&ordersSnapshot(env.DB,env)
 ]);
 return Response.json({...(full?{asOf:new Date().toISOString(),recent:recent.results,history:history.results,proof:proof.results,radar:radar.results,manager,resources,internalTasks,reviews,focus,pools,orders}:{}),workMemory,paymentVerification:"ledger_evidence_reference_not_live_chain_check",verifiedPayments:proof.results.length?proof.results.map(p=>p.currency+" "+p.total_minor+" unità minime").join(" / "):"Nessun pagamento con riferimento e data di verifica",message:"Registro D1 raggiungibile. "+runs.results.length+" esecuzioni recenti registrate.",tasks:tasks.results,totals:totals.results,runs:runs.results,opportunities:opportunities.results,payments:payments.results,agentsConfigured:5},{headers});
 }catch{return Response.json({verifiedPayments:null,message:"Registro non disponibile."},{status:503,headers});}
}
