export async function mintVerifiedPayments(db){
 const result=await db.prepare("INSERT OR IGNORE INTO aionc_ledger (id,account,units,reason) SELECT 'payment:' || id,'owner',500000000,'verified_payment' FROM payments WHERE amount_minor>0 AND length(evidence_ref)>0 AND length(verified_at)>0").run();
 return {mintedEvents:result.meta?.changes??0,unitsPerEvent:5,internalOnly:true};
}
export async function currencySnapshot(db){
 const balances=await db.prepare("SELECT account,balance_minor FROM aionc_balances").all();
 const supply=await db.prepare("SELECT COALESCE(SUM(units),0) AS units FROM aionc_ledger").first();
 const events=await db.prepare("SELECT id,account,units,reason,created_at FROM aionc_ledger ORDER BY created_at DESC LIMIT 50").all();
 return {symbol:"AIONC",decimals:8,internalOnly:true,supplyMinor:supply.units,balances:balances.results,events:events.results};
}
