import {today,usageSnapshot} from "./usage-meter.mjs";
import {skillsSnapshot} from "./shared-skills.mjs";
import {planSnapshot,AGENTS} from "./day-plan.mjs";
import {teamComparison} from "../manager/team-eval.mjs";
// The registry's own numbers, used by the roadmap page and by the daily review. Null means "not measured", never zero.
const names=AGENTS.map(a=>"'"+a+"'").join(",");
export async function systemFacts(db,now=Date.now()){
 const iso=t=>new Date(t).toISOString(),since=iso(now-86400000),day=today(now);
 const one=async(sql,...args)=>{try{return await db.prepare(sql).bind(...args).first()}catch{return null}};
 const [runs,engines,offers,paid,orders,pools,memory,audits,usage,skills,plan,team,clock]=await Promise.all([
  one(`SELECT COUNT(*) cycles,SUM(status='research_complete') completed,SUM(status='failed') failed,SUM(status='interrupted') interrupted,COUNT(DISTINCT agent) agents,MAX(started_at) last
   FROM agent_runs WHERE agent IN (${names}) AND started_at>=?`,since),
  one("SELECT SUM(ok) ok,SUM(failed) failed,SUM(tokens) tokens,SUM(ok>0) working FROM ai_daily_usage WHERE day>=?",today(now-86400000)),
  one("SELECT COUNT(*) found,SUM(status='eligible') eligible,SUM(status='rejected') rejected,SUM(status IN ('submitted','paid')) submitted FROM opportunities"),
  one("SELECT COUNT(*) n FROM payments WHERE amount_minor>0 AND length(evidence_ref)>0 AND length(verified_at)>0"),
  one("SELECT COUNT(*) checked,SUM(submitted_at IS NOT NULL) submitted,SUM(status IN ('accepted','paid')) accepted FROM work_orders"),
  one("SELECT COUNT(*) found,SUM(verdict IN ('candidate','needs_human')) valid,SUM(choice='done') done FROM pool_candidates"),
  one("SELECT COUNT(*) notes,COALESCE(SUM(used),0) used,COUNT(DISTINCT engine) engines FROM ai_shared_memory"),
  one("SELECT SUM(status='verified') verified,SUM(status='failed') failed FROM internal_tasks"),
  usageSnapshot(db,now),skillsSnapshot(db),planSnapshot(db,now),teamComparison(db).catch(()=>null),
  // One clock at least starts every five minutes: a slot without any run is a real interruption.
  one("SELECT COUNT(DISTINCT CAST(strftime('%s',started_at)/300 AS INTEGER)) slots FROM agent_runs WHERE started_at>=? AND started_at<?",iso(Math.floor(now/300000)*300000-86400000),iso(Math.floor(now/300000)*300000))]);
 return {day,runs,engines,offers,paid,orders,pools,memory,audits,usage,skills,plan,team,clock};
}
