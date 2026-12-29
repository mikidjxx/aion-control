import {checkMarkup,readSite,siteUrl,SITE_RULES_EN} from "./site-check.mjs";
import {received} from "./work-executor.mjs";
// Sells the accessibility check to other programs, one call at a time, with the x402 protocol (version 2).
// The buyer signs a USDC transfer on Base to Master's public address. A facilitator checks and sends it, and pays the gas.
// AION never holds a key, and cannot spend: it only receives. Off unless AION_PAID_API is "true".
export const PAID_PATH="/api/site-check";
export const PRICE="20000"; // 0.02 USDC, six decimals
export const SALES_SCHEMA="CREATE TABLE IF NOT EXISTS api_sales(nonce TEXT PRIMARY KEY,url TEXT NOT NULL,payer TEXT NOT NULL,amount INTEGER NOT NULL,status TEXT NOT NULL CHECK(status IN ('working','settling','settled','confirmed','failed')),tx TEXT,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL)";
const network="eip155:8453",asset="0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",facilitator="https://facilitator.payai.network";
const isAddress=s=>/^0x[0-9a-fA-F]{40}$/.test(s??""),isTx=s=>/^0x[0-9a-fA-F]{64}$/.test(s??""),same=(a,b)=>typeof a==="string"&&typeof b==="string"&&a.toLowerCase()===b.toLowerCase();
export const paidApiOn=env=>env.AION_PAID_API==="true"&&isAddress(env.AION_EVM_ADDRESS);
const encode=x=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(x))));
const decode=s=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0))));
const reply=(body,status=200,headers={})=>Response.json(body,{status,headers:{"Cache-Control":"no-store",...headers}});
export const requirements=env=>({scheme:"exact",network,amount:PRICE,asset,payTo:env.AION_EVM_ADDRESS,maxTimeoutSeconds:90,extra:{name:"USD Coin",version:"2"}});
const sample={url:"https://example.com/",title:"Example",total:3,readable:true,findings:[{id:"image",wcag:"1.1.1",count:3,problem:SITE_RULES_EN.image[0],fix:SITE_RULES_EN.image[1],samples:["<img src=\"cup.jpg\">"]}]};
export function offer(env,request,error){
 const page=new URL(request.url);
 return {x402Version:2,error,resource:{url:page.origin+PAID_PATH,mimeType:"application/json",serviceName:"AION accessibility check",tags:["accessibility","wcag","html","audit"],
  description:"First accessibility check of one public web page: missing alt text, labels, names, language, title, blocked zoom and mouse-only controls, each with the WCAG criterion, code samples and the fix. Markup only: no contrast test, no scripts run, not a statement of conformity. You pay only when the page can be read."},
  accepts:[requirements(env)],
  extensions:{bazaar:{info:{input:{type:"http",method:"GET",queryParams:{url:"https://example.com/"}},output:{type:"json",example:sample}},
   schema:{$schema:"https://json-schema.org/draft/2020-12/schema",type:"object",properties:{input:{type:"object",properties:{type:{type:"string",const:"http"},method:{type:"string",enum:["GET"]},queryParams:{type:"object",properties:{url:{type:"string",description:"Public https page to check"}},required:["url"]}},required:["type","method"],additionalProperties:false},output:{type:"object",properties:{type:{type:"string"},example:{type:"object"}},required:["type"]}},required:["input"]}}}};
}
// Checked here too, so a mistake of the facilitator cannot give the work away or send the money elsewhere.
export function readPayment(header,env,now){
 let p;try{if(header.length>8000)return null;p=decode(header)}catch{return null}
 const want=requirements(env),got=p?.accepted,a=p?.payload?.authorization;
 if(p?.x402Version!==2||!got||got.scheme!==want.scheme||got.network!==want.network||String(got.amount)!==want.amount||!same(got.asset,want.asset)||!same(got.payTo,want.payTo))return null;
 if(!a||!same(a.to,want.payTo)||String(a.value)!==want.amount||!isAddress(a.from)||!isTx(a.nonce)||!/^0x[0-9a-fA-F]+$/.test(p.payload.signature??""))return null;
 // Enough time left to do the work and send the payment.
 if(!(Number(a.validAfter)<=now/1000)||!(Number(a.validBefore)>now/1000+20))return null;
 return {payload:p,nonce:a.from.toLowerCase()+":"+a.nonce.toLowerCase(),payer:a.from.toLowerCase()};
}
async function ask(path,payment,env,fetcher){
 const r=await fetcher(facilitator+path,{method:"POST",redirect:"error",headers:{"Content-Type":"application/json"},body:JSON.stringify({x402Version:2,paymentPayload:payment.payload,paymentRequirements:requirements(env)}),signal:AbortSignal.timeout(path==="/settle"?40000:10000)});
 return r.json();
}
export async function paidSiteCheck({env,request},{fetcher=fetch,now=Date.now}={}){
 if(!paidApiOn(env))return reply({error:"Not found"},404);
 const unpaid=error=>{const body=offer(env,request,error);return reply(body,402,{"PAYMENT-REQUIRED":encode(body)})};
 const header=request.headers.get("PAYMENT-SIGNATURE");
 if(!header)return unpaid("PAYMENT-SIGNATURE header is required");
 const url=siteUrl(new URL(request.url).searchParams.get("url")??"");
 if(!url)return reply({error:"invalid_url",charged:false},400);
 const payment=readPayment(header,env,now());
 if(!payment)return unpaid("invalid_payload");
 let verdict;try{verdict=await ask("/verify",payment,env,fetcher)}catch{return reply({error:"payment_service_unavailable",charged:false},503)}
 if(verdict?.isValid!==true)return unpaid(String(verdict?.invalidReason??"invalid_payment").slice(0,80));
 const db=env.DB,set=(status,tx=null)=>db.prepare("UPDATE api_sales SET status=?,tx=COALESCE(?,tx),updated_at=? WHERE nonce=?").bind(status,tx,now(),payment.nonce).run();
 await db.prepare(SALES_SCHEMA).run();
 // One authorization buys one check, also when it arrives twice at the same moment.
 const mine=await db.prepare("INSERT OR IGNORE INTO api_sales(nonce,url,payer,amount,status,created_at,updated_at) VALUES(?,?,?,?,'working',?,?)").bind(payment.nonce,url,payment.payer,Number(PRICE),now(),now()).run();
 if(!mine.meta.changes)return reply({error:"payment_already_used"},409);
 let page;try{page=await readSite(url,fetcher)}catch{page={error:"unavailable"}}
 if(page.error){await set("failed");return reply({error:"page_"+page.error,charged:false},422)}
 const {title,findings,readable}=checkMarkup(page.raw);
 // Written before the money moves: an interrupted call is visible afterwards.
 await set("settling");
 // The same request sent again asks for the outcome: it cannot move the money twice.
 let done;for(let k=0;k<2&&done?.success!==true;k++)try{done=await ask("/settle",payment,env,fetcher);if(done.success!==true&&done.errorReason!=="settlement_pending")break}catch{}
 if(!done)return reply({error:"payment_unconfirmed"},502);
 if(done?.success!==true||!isTx(done.transaction)){
  // Pending means the transfer may still arrive: keep it for the check on chain.
  if(isTx(done?.transaction)){await set("settled",done.transaction);return reply({error:"payment_pending",transaction:done.transaction},502)}
  await set("failed");return unpaid(String(done?.errorReason??"settlement_failed").slice(0,80));
 }
 await set("settled",done.transaction);
 return reply({url,title,total:findings.reduce((n,f)=>n+f.count,0),readable,truncated:!!page.truncated,
  findings:findings.map(f=>({id:f.id,wcag:SITE_RULES_EN[f.id][2],count:f.count,problem:SITE_RULES_EN[f.id][0],fix:SITE_RULES_EN[f.id][1],samples:f.samples})),
  limits:"Markup only. Contrast, keyboard order and content added by scripts are not checked. This is not a statement of conformity."},200,
  {"PAYMENT-RESPONSE":encode({success:true,transaction:done.transaction,network,payer:payment.payer})});
}
// A sale becomes income only when the transfer to the address is seen on Base.
export async function confirmSales(env,{fetcher=fetch,now=Date.now()}={}){
 if(!paidApiOn(env))return 0;
 const db=env.DB;let row;
 try{row=await db.prepare("SELECT nonce,tx FROM api_sales WHERE status='settled' AND updated_at<? ORDER BY updated_at LIMIT 1").bind(now-60000).first()}
 catch(e){if(/no such table/i.test(String(e?.message)))return 0;throw e}
 if(!row)return 0;
 const mark=status=>db.prepare("UPDATE api_sales SET status=?,updated_at=? WHERE nonce=?").bind(status,now,row.nonce);
 let amount;try{amount=await received(row.tx,env.AION_EVM_ADDRESS,fetcher)}catch{await mark("settled").run();return 0}
 if(!amount){await mark("failed").run();return 0}
 const evidence="https://basescan.org/tx/"+row.tx.toLowerCase();
 await db.batch([
  db.prepare("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES('AION API:site-check','Test & Earn',?,'Accessibility check sold to programs','paid') ON CONFLICT(id) DO UPDATE SET status='paid'").bind("https://aion-control.mikistassi97.workers.dev"+PAID_PATH),
  db.prepare("INSERT OR IGNORE INTO payments(id,opportunity_id,amount_minor,currency,evidence_ref,verified_at) VALUES(?,'AION API:site-check',?,'USDC',?,?)").bind("base:"+row.tx.toLowerCase(),amount,evidence,new Date(now).toISOString()),
  mark("confirmed")
 ]);
 return amount;
}

