const types=["episodic","semantic","procedural","strategic","economic"];
export async function initializeMemory(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS memory_pro (id TEXT PRIMARY KEY, kind TEXT NOT NULL, content TEXT NOT NULL, source TEXT NOT NULL, created INTEGER NOT NULL)").run();
}
export async function remember(db,entry){
 if(!types.includes(entry.kind))throw Error("Invalid memory type");
 for(const k of ["id","content","source"])if(typeof entry[k]!=="string"||!entry[k].trim()||entry[k].length>(k==="content"?4000:200))throw Error("Invalid memory");
 await db.prepare("INSERT OR IGNORE INTO memory_pro VALUES (?,?,?,?,?)").bind(entry.id,entry.kind,entry.content,entry.source,Date.now()).run();
}
export async function recall(db,kind){
 if(!types.includes(kind))throw Error("Invalid memory type");
 const r=await db.prepare("SELECT * FROM memory_pro WHERE kind=? ORDER BY created DESC LIMIT 50").bind(kind).all();
 return r.results.map(x=>({...x,verification:"unverified"}));
}
