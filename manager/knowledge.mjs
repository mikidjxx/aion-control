// Provenance-aware knowledge graph; assertions remain unverified until reviewed.
export async function initializeKnowledge(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS knowledge_edges (id TEXT PRIMARY KEY, subject TEXT NOT NULL, predicate TEXT NOT NULL, object TEXT NOT NULL, source TEXT NOT NULL, agent TEXT NOT NULL, created INTEGER NOT NULL)").run();
}
export async function addAssertion(db,a){
 for(const k of ["id","subject","predicate","object","source","agent"])if(typeof a[k]!=="string"||!a[k].trim()||a[k].length>500)throw Error("Invalid assertion");
 const url=new URL(a.source);if(url.protocol!=="https:"||url.username||url.password||url.search||url.hash)throw Error("Public source URL required");
 await db.prepare("INSERT OR IGNORE INTO knowledge_edges VALUES (?,?,?,?,?,?,?)").bind(a.id,a.subject,a.predicate,a.object,a.source,a.agent,Date.now()).run();
}
export async function related(db,subject){
 const r=await db.prepare("SELECT * FROM knowledge_edges WHERE subject=? OR object=? ORDER BY created DESC LIMIT 100").bind(subject,subject).all();
 return r.results.map(e=>({...e,verification:"unverified"}));
}
