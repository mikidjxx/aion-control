export async function onRequestGet({env}) {
 let database="unbound";
 if(env.DB){try{await env.DB.prepare("SELECT COUNT(*) FROM agent_runs").first();database="ready"}catch{database="schema_missing_or_unavailable"}}
 return Response.json({service:"aion-control",release:"redirect-manual-v2",database,telemetry:"not_connected",timestamp:new Date().toISOString()},{headers:{"Cache-Control":"no-store"}});
}