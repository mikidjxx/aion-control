export async function onRequestGet({env}) {
 const headers={"Cache-Control":"no-store"};
 if(!env.DB) return Response.json({verifiedPayments:null,message:"Database D1 non collegato.",agentsConfigured:5},{headers});
 try {
 const [payments, runs, opportunities]=await Promise.all([
 env.DB.prepare("SELECT currency, SUM(amount_minor) AS total_minor, COUNT(*) AS count FROM payments GROUP BY currency").all(),
 env.DB.prepare("SELECT agent, status, started_at, finished_at FROM agent_runs ORDER BY started_at DESC LIMIT 20").all(),
 env.DB.prepare("SELECT status, COUNT(*) AS count FROM opportunities GROUP BY status").all()
 ]);
 return Response.json({verifiedPayments:payments.results.length?payments.results.map(p=>p.currency+" "+p.total_minor+" unità minime").join(" / "):"Nessun pagamento registrato",message:"Registro D1 raggiungibile. "+runs.results.length+" esecuzioni recenti registrate.",runs:runs.results,opportunities:opportunities.results,payments:payments.results,agentsConfigured:5},{headers});
 }catch{return Response.json({verifiedPayments:null,message:"Registro non disponibile."},{status:503,headers});}
}