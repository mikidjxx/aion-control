// Import bounded OpenAPI fragments from operator configuration. No URLs are fetched.
export function learn(raw){
 if(typeof raw!=="string"||raw.length>64000)return [];
 let docs;
 try{docs=JSON.parse(raw)}catch{return []}
 if(!docs||Array.isArray(docs)||typeof docs!=="object")return [];
 const rows=[];
 for(const [name,spec] of Object.entries(docs).slice(0,32)){
  if(!/^[a-z][a-z0-9_]{1,39}$/.test(name)||typeof spec?.openapi!=="string"||!/^3\./.test(spec.openapi))continue;
  const op=spec.paths?.["/v1/chat/completions"]?.post??spec.paths?.["/chat/completions"]?.post;
  if(!op?.responses?.["200"])continue;
  const schemes=Object.values(spec.components?.securitySchemes||{});
  const auth=schemes.some(s=>s?.scheme==="bearer")?"bearer":schemes.some(s=>s?.type==="apiKey")?"apiKey":"unknown";
  const hint=Object.keys(op.responses["200"].headers||{}).filter(k=>/^x-ratelimit-(remaining|limit|reset)(-requests|-tokens)?$/i.test(k)).slice(0,6).join(", ");
  const version=typeof spec.info?.version==="string"?spec.info.version:"";
  rows.push([name,/^v?[0-9.]{1,20}$/.test(version)?version:null,"chat_completions",auth,hint]);
 }
 return rows;
}
export async function importDocs(db,raw,time){
 const statements=[];
 for(const row of learn(raw)){
  statements.push(db.prepare("INSERT OR IGNORE INTO ai_infrastructure(provider,infrastructure_type,status,enabled,zero_cost_verified) VALUES(?,?,'adapter_review',0,0)").bind(row[0],row[0].startsWith('local_')?'local':'cloud'));
  statements.push(db.prepare(`INSERT INTO ai_documentation VALUES(?,?,?,?,?,?) ON CONFLICT(provider) DO UPDATE SET
   version=excluded.version,protocol=excluded.protocol,auth=excluded.auth,quota_hint=excluded.quota_hint,updated_at=excluded.updated_at
   WHERE version IS NOT excluded.version OR auth<>excluded.auth OR quota_hint<>excluded.quota_hint`).bind(...row,new Date(time).toISOString()));
 }
 if(statements.length)await db.batch(statements);
}
