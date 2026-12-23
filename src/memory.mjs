export async function recall(db,agent){
 const rows=await db.prepare("SELECT summary,status,finished_at FROM agent_runs WHERE agent=? AND finished_at IS NOT NULL ORDER BY started_at DESC LIMIT 100").bind(agent).all();
 const history=rows.results??[];
 const observations=new Map();
 for(const row of history){try{for(const s of JSON.parse(row.summary).sources??[]){if(typeof s.source!=="string")continue;const v=observations.get(s.source)??{attempts:0,successes:0};v.attempts++;if(s.ok)v.successes++;observations.set(s.source,v)}}catch{}}
 return {history,profile:[...observations].map(([source,v])=>({source,...v})),observations:history.length};
}
