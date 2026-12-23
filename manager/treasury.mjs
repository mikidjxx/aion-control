export async function createTreasury(db){
 await db.prepare("CREATE TABLE IF NOT EXISTS treasury_receipts (id TEXT PRIMARY KEY, usd_micros INTEGER NOT NULL, evidence TEXT NOT NULL)").run();
 return {async record(r,{hostVerified=false}={}){
 if(!hostVerified||typeof r.id!=="string"||!r.id||!Number.isSafeInteger(r.usdMicros)||r.usdMicros<=0||typeof r.evidence!=="string"||!r.evidence)throw Error("Verified receipt required");
 await db.prepare("INSERT OR IGNORE INTO treasury_receipts VALUES(?,?,?)").bind(r.id,r.usdMicros,r.evidence).run();
 },async summary(){const r=await db.prepare("SELECT COUNT(*) n,COALESCE(SUM(usd_micros),0) total FROM treasury_receipts").first();return {receipts:r.n,recordedUsdMicros:r.total,automaticSpending:false,verification:"host_attested"};}};
}
