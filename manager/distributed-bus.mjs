export async function createDistributedBus(db,agents){
 const allowed=new Set(agents);
 await db.prepare("CREATE TABLE IF NOT EXISTS cognitive_messages (sender TEXT NOT NULL, recipient TEXT NOT NULL, topic TEXT NOT NULL, experience TEXT NOT NULL, created INTEGER NOT NULL, PRIMARY KEY(sender,recipient,experience))").run();
 return {async publish({from,to,topic,experienceId}){
 if(!allowed.has(from)||!allowed.has(to)||typeof topic!=="string"||!topic||topic.length>128||typeof experienceId!=="string"||!experienceId||experienceId.length>128)throw Error("Invalid message");
 const r=await db.prepare("INSERT OR IGNORE INTO cognitive_messages SELECT ?,?,?,?,? WHERE (SELECT COUNT(*) FROM cognitive_messages WHERE recipient=?)<100").bind(from,to,topic,experienceId,Date.now(),to).run();
 return {status:r.meta?.changes===1?"queued":"duplicate_or_full"};
 },async receive(agent){
 if(!allowed.has(agent))throw Error("Unknown agent");
 const r=await db.prepare("SELECT sender AS 'from',recipient AS 'to',topic,experience AS experienceId FROM cognitive_messages WHERE recipient=? ORDER BY created,sender,experience LIMIT 1").bind(agent).first();
 return r??null;
 },async acknowledge(agent,{from,experienceId}){
 if(!allowed.has(agent)||!allowed.has(from))throw Error("Unknown agent");
 const r=await db.prepare("DELETE FROM cognitive_messages WHERE recipient=? AND sender=? AND experience=?").bind(agent,from,experienceId).run();
 return r.meta?.changes===1;
 }};
}
