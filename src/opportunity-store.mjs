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
 // D1 allows at most 100 SQL parameters. 20 opportunities fit in one statement.
 const unique=[...new Map(rows.map(r=>[r.id,r])).values()];
 for(let i=0;i<unique.length;i+=20){
  const part=unique.slice(i,i+20);
  const results=await db.batch([
   db.prepare("INSERT OR IGNORE INTO opportunities(id,agent,source_url,title,status) VALUES "+part.map(()=>"(?,?,?,?,'discovered')").join(",")).bind(...part.flatMap(r=>[r.id,agent,r.url,r.title])),
   db.prepare("INSERT OR IGNORE INTO task_telemetry(task_id,platform,stage,discovered_at,last_update_at) SELECT id,substr(id,1,instr(id,':')-1),'discovered',created_at,created_at FROM opportunities WHERE id IN ("+part.map(()=>"?").join(",")+")").bind(...part.map(r=>r.id))
  ]);
  inserted+=results[0].meta.changes??0;
 }
 return {discovered:rows.length,inserted,eligible:0,submitted:0,credited:false};
}
