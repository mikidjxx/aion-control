export async function onRequestGet({env}) {
 let database="unbound",taskQueue="unbound";
 if(env.DB){
  try{await env.DB.prepare("SELECT 1 FROM agent_runs LIMIT 1").first();database="ready"}catch{database="schema_missing_or_unavailable"}
  try{await env.DB.prepare("SELECT 1 FROM internal_tasks LIMIT 1").first();taskQueue="schema_ready"}catch{taskQueue="initialization_pending"}
 }
 return Response.json({service:"aion-control",release:"task-routing-v3",database,taskQueue,timestamp:new Date().toISOString()},{headers:{"Cache-Control":"no-store"}});
}
