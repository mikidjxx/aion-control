// Master paused everything about AIONC on 25 December 2026. Set AION_AIONC to "true" to start again.
export const aioncOn=env=>env.AION_AIONC==="true";
export async function mintVerifiedPayments(db){
 const activity=await db.prepare(`INSERT OR IGNORE INTO aionc_ledger(id,account,units,reason)
 SELECT 'activity:'||id,'owner',1000000,'productive_agent_cycle'
 FROM agent_runs WHERE agent IN ('Crypto Work','Node & Network','Dust & Rewards','Test & Earn','Survey Agent')
 AND status='research_complete' AND finished_at IS NOT NULL
 AND started_at >= '2026-12-23T04:04:00Z'
 AND started_at >= strftime('%Y-%m-%dT%H:%M:%fZ','now','-2 days')
 AND CASE WHEN json_valid(summary) THEN EXISTS(SELECT 1 FROM json_each(summary,'$.sources') WHERE json_extract(value,'$.ok')=1) ELSE 0 END`).run();
 const result=await db.prepare("INSERT OR IGNORE INTO aionc_ledger (id,account,units,reason) SELECT 'payment:' || id,'owner',500000000,'verified_payment' FROM payments WHERE amount_minor>0 AND length(evidence_ref)>0 AND length(verified_at)>0").run();
 return {activityEvents:activity.meta?.changes??0,mintedEvents:result.meta?.changes??0,unitsPerEvent:5,internalOnly:true};
}
export async function currencySnapshot(db){
 const balances=await db.prepare("SELECT account,balance_minor FROM aionc_balances").all();
 const supply=await db.prepare("SELECT COALESCE(SUM(units),0) AS units FROM aionc_ledger").first();
 const events=await db.prepare("SELECT id,account,units,reason,created_at FROM aionc_ledger ORDER BY created_at DESC LIMIT 50").all();
 return {symbol:"AIONC",decimals:8,internalOnly:true,supplyMinor:supply.units,balances:balances.results,events:events.results};
}

