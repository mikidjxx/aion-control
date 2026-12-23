const markets=new Set(["Silicon Wage","AgentPay"]);
export function candidates(results){
 const out=[];
 for(const r of results){
 if(!markets.has(r.name)||!r.data)continue;
 const rows=Array.isArray(r.data)?r.data:r.data.jobs??r.data.tasks??r.data.data;
 if(!Array.isArray(rows))continue;
 for(const item of rows.slice(0,20)){
 if(!item||!["string","number"].includes(typeof item.id)||typeof item.title!=="string"||!item.title.trim())continue;
 const id=String(item.id);if(id.length>200)continue;
 out.push({id:r.name+":"+id,title:item.title.slice(0,300),url:r.url});
 }
 }
 return out;
}
export async function persistCandidates(db,agent,results){
 const rows=candidates(results);let inserted=0;
 for(const r of rows){
 const result=await db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES(?,?,?,?,?)").bind(r.id,agent,r.url,r.title,"discovered").run();
 inserted+=result.meta.changes??0;
  await db.prepare("INSERT OR IGNORE INTO task_telemetry(task_id,platform,stage,discovered_at,last_update_at) SELECT id,?, 'discovered',created_at,created_at FROM opportunities WHERE id=?").bind(r.id.split(":")[0],r.id).run();
 }
 return {discovered:rows.length,inserted,eligible:0,submitted:0,credited:false};
}
