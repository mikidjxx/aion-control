// Shared experience store. Only trusted host may attest verification.
export async function createCollective(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS collective (id TEXT PRIMARY KEY, agent TEXT NOT NULL, topic TEXT NOT NULL, lesson TEXT NOT NULL, evidence TEXT NOT NULL, verified INTEGER NOT NULL DEFAULT 0, created INTEGER NOT NULL)").run();
 return {async contribute(e){
 for(const k of ["id","agent","topic","lesson","evidence"])if(typeof e[k]!=="string"||!e[k].trim()||e[k].length>(k==="lesson"?4000:256))throw Error("Invalid experience");
 await db.prepare("INSERT OR IGNORE INTO collective VALUES (?,?,?,?,?,0,?)").bind(e.id,e.agent,e.topic,e.lesson,e.evidence,Date.now()).run();
 },async recall(topic){
 const r=await db.prepare("SELECT * FROM collective WHERE topic=? ORDER BY verified DESC, created DESC LIMIT 20").bind(topic).all();return r.results;
 }};
}
