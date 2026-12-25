import {eurRates,euroOf} from "./coin-value.mjs";
// Which offers are worth showing and planning: fixed rules and one minimum per kind that Mirko sets in the dashboard.
// Changing a minimum changes only what is shown and planned next: no verdict is rewritten, so it can always be undone.
export const MINIMUMS=Object.freeze([1,5,20,50,100,250]);
// A paid job takes work, a free claim does not.
export const DEFAULT_MINIMUM=Object.freeze({jobs:20,pools:5});
export const MINIMUM_SCHEMA=`CREATE TABLE IF NOT EXISTS value_minimums(
 kind TEXT PRIMARY KEY CHECK(kind IN ('jobs','pools')),minimum_eur INTEGER NOT NULL CHECK(minimum_eur>0),updated_at TEXT NOT NULL)`;
export async function readMinimums(db){
 const out={...DEFAULT_MINIMUM};
 try{for(const r of (await db.prepare("SELECT kind,minimum_eur FROM value_minimums").all()).results)if(Object.hasOwn(out,r.kind)&&MINIMUMS.includes(r.minimum_eur))out[r.kind]=r.minimum_eur}
 catch{} // Before the first choice the table does not exist.
 return out;
}
export const readMinimum=async(db,kind="jobs")=>(await readMinimums(db))[kind];
export async function saveMinimum(db,kind,eur,now=Date.now()){
 if(typeof kind!=="string"||!Object.hasOwn(DEFAULT_MINIMUM,kind)||!MINIMUMS.includes(eur))throw Error("Invalid minimum");
 await db.prepare(MINIMUM_SCHEMA).run();
 await db.prepare("INSERT INTO value_minimums(kind,minimum_eur,updated_at) VALUES(?,?,?) ON CONFLICT(kind) DO UPDATE SET minimum_eur=excluded.minimum_eur,updated_at=excluded.updated_at").bind(kind,eur,new Date(now).toISOString()).run();
 return {kind,eur};
}
// Dollars have a cautious rate of their own for when no reading is stored. Other coins without a rate have no known value.
const dollars={EUR:1,USD:.8,USDC:.8,USDT:.8};
// Only the stored copy: the search for pools keeps it fresh, so opening the dashboard waits for no other site.
export const storedRates=async db=>({...dollars,...await eurRates(db,{fetcher:async()=>({ok:false})}).catch(()=>null)});
export function worthIt(offer,minimum,rates=dollars){
 const value=offer?.amount==null?null:euroOf(offer,rates),eur=value>0?value:null;
 return {ok:eur!=null&&eur>=minimum,eur,reason:eur==null?"value_unknown":eur<minimum?"too_small":null};
}
// The reward of a stored review, in units of its currency.
export const offerOf=r=>({amount:r.reward_minor==null?null:r.reward_minor/10**(r.currency_decimals??0),currency:r.currency});
// Why a reviewed offer stays out of the list, or null. The first reason that applies is the one counted.
export function filterReason(row,minimum,rates){
 const r=worthIt(offerOf(row),minimum,rates);
 if(r.reason)return r.reason;
 if(row.reasons.some(x=>["payer_not_confirmed","reward_not_fixed"].includes(x)))return "payment_unsure";
 return row.reasons.includes("requires_person")?"requires_person":null;
}
