export async function onRequestGet({env}) {
 const headers={"Cache-Control":"no-store"};
 if(!env.DB) return Response.json({verifiedPayments:null,message:"Database D1 non collegato.",agentsConfigured:5},{headers});
 try {
 const [payments, runs, opportunities, tasks, totals]=await Promise.all([
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments GROUP BY currency").all(),
 env.DB.prepare("SELECT agent, status, started_at, finished_at, summary FROM agent_runs ORDER BY started_at DESC LIMIT 20").all(),
 env.DB.prepare("SELECT status, COUNT(*) AS count FROM opportunities GROUP BY status").all(),
 env.DB.prepare("SELECT t.*,o.agent,o.title FROM task_telemetry t JOIN opportunities o ON o.id=t.task_id ORDER BY t.last_update_at DESC LIMIT 50").all(),
 env.DB.prepare("SELECT stage,currency,currency_decimals,COUNT(*) AS count,SUM(reward_minor) AS reward_minor,SUM(cost_minor) AS cost_minor FROM task_telemetry GROUP BY stage,currency,currency_decimals").all()
 ]);
 return Response.json({verifiedPayments:payments.results.length?payments.results.map(p=>p.currency+" "+p.total_minor+" unità minime").join(" / "):"Nessun pagamento registrato",message:"Registro D1 raggiungibile. "+runs.results.length+" esecuzioni recenti registrate.",tasks:tasks.results,totals:totals.results,runs:runs.results,opportunities:opportunities.results,payments:payments.results,agentsConfigured:5},{headers});
 }catch{return Response.json({verifiedPayments:null,message:"Registro non disponibile."},{status:503,headers});}
}