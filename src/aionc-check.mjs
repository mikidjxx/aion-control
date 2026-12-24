import {checkMarkup,readSite,siteUrl,SITE_RULES} from "./site-check.mjs";
// Trial: one accessibility check for 1 test AIONC, burned on Base Sepolia. No real value, never an income.
// The buyer burns with burn(1 AIONC) followed by SHA-256 of a secret code. The contract ignores the extra bytes;
// here they prove who paid, because only the buyer knows the code. No signature, key or address is stored.
export const CHECK_PATH="/api/aionc-check";
export const CONTRACT="0x85374646fad7b2f17809d6405269569d28357cb8",PRICE=100000000n;
export const AIONC_CHECK_SCHEMA="CREATE TABLE IF NOT EXISTS aionc_checks(tx TEXT PRIMARY KEY,attempts INTEGER NOT NULL DEFAULT 0,busy_until INTEGER NOT NULL DEFAULT 0,report TEXT,created_at INTEGER NOT NULL,delivered_at INTEGER)";
// SHA-256 of the two wallets that take part in the trial: the service is not open to the public.
export const BUYERS=["4effdded7ba7e9fc26efb41408e84168e3ba8728c4029173bf3a8a83733b4014","02af7f6b5a71ba88ae34567ac5637f0d3c643a56b6bdf37d6719072c697077f2"];
const RPC="https://sepolia.base.org",ATTEMPTS=10;
const isHash=s=>typeof s==="string"&&/^0x[0-9a-f]{64}$/.test(s);
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
export const sha256=async text=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text))),n=>n.toString(16).padStart(2,"0")).join("");
export const burnData=async code=>"0x42966c68"+PRICE.toString(16).padStart(64,"0")+await sha256(code);
async function chain(method,tx,fetcher){
 const r=await fetcher(RPC,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params:[tx]}),signal:AbortSignal.timeout(7000)});
 const x=await r.json();if(!r.ok||x.error||!("result" in x))throw Error("rpc");
 return x.result;
}
async function payment(tx,code,buyers,fetcher){
 const sent=await chain("eth_getTransactionByHash",tx,fetcher);
 if(!sent)return "pending";
 if(sent.to?.toLowerCase()!==CONTRACT||sent.input?.toLowerCase()!==await burnData(code)||!buyers.includes(await sha256(String(sent.from).toLowerCase())))return "invalid";
 const receipt=await chain("eth_getTransactionReceipt",tx,fetcher);
 return !receipt?"pending":receipt.status==="0x1"?"paid":"invalid";
}
export async function aioncSiteCheck({env,request},{fetcher=fetch,now=Date.now,buyers=BUYERS}={}){
 let x;try{const raw=await request.text();if(raw.length<=800)x=JSON.parse(raw)}catch{}
 const tx=typeof x?.tx==="string"?x.tx.toLowerCase():"",url=typeof x?.url==="string"?siteUrl(x.url.trim()):null;
 if(!isHash(tx)||!isHash(x.code))return reply({error:"invalid_payment"},400);
 if(!url)return reply({error:"invalid_url"},400);
 let state;try{state=await payment(tx,x.code,buyers,fetcher)}catch{return reply({error:"network_unavailable"},503)}
 if(state==="pending")return reply({error:"payment_pending"},409);
 if(state!=="paid")return reply({error:"invalid_payment"},402);
 const db=env.DB,start=now();
 await db.prepare(AIONC_CHECK_SCHEMA).run();
 await db.prepare("INSERT OR IGNORE INTO aionc_checks(tx,created_at) VALUES(?,?)").bind(tx,start).run();
 // One payment gives one report, also when it arrives twice at the same moment.
 const mine=await db.prepare("UPDATE aionc_checks SET attempts=attempts+1,busy_until=? WHERE tx=? AND report IS NULL AND busy_until<? AND attempts<?").bind(start+60000,tx,start,ATTEMPTS).run();
 if(!mine.meta.changes){
  const row=await db.prepare("SELECT report,attempts,busy_until FROM aionc_checks WHERE tx=?").bind(tx).first();
  // Asking again gives back the report already paid, whatever page is asked now.
  if(row.report)return reply({...JSON.parse(row.report),repeated:true,rules:SITE_RULES});
  return row.busy_until>=start?reply({error:"busy"},409):reply({error:"too_many_attempts"},429);
 }
 // The payment is used up only by a delivered report: a page that cannot be read leaves it valid.
 const free=error=>db.prepare("UPDATE aionc_checks SET busy_until=0 WHERE tx=? AND report IS NULL").bind(tx).run().then(()=>reply({error,paymentStillValid:true},422));
 let page;try{page=await readSite(url,fetcher)}catch{page={error:"unavailable"}}
 if(page.error)return free("page_"+page.error);
 const {title,findings,readable}=checkMarkup(page.raw);
 if(!readable)return free("page_needs_scripts");
 const report={url,title,findings,total:findings.reduce((n,f)=>n+f.count,0),truncated:!!page.truncated,checkedAt:now()};
 await db.prepare("UPDATE aionc_checks SET report=?,delivered_at=?,busy_until=0 WHERE tx=? AND report IS NULL").bind(JSON.stringify(report),now(),tx).run();
 return reply({...report,rules:SITE_RULES});
}
