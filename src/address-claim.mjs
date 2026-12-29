// The only place where AION enters Master's public address on a site by itself. Master asked for it on 2026-12-25:
// "i lavori dove c'è da incollare i wallet li faccia da soli", the ones worth a few cents included.
// It fails closed: a site that is silent about programs, hides a human check or costs something gets nothing, and so
// does a large prize without a payment on chain. A small one is simply tried once. One request per site, never repeated. No key, signature or wallet connection exists here.
import {eurRates} from "./coin-value.mjs";
import {worth,assessPool,botsPolicy,pageText,poolUrl} from "./pool-finder.mjs";
const minute=60000,hour=60*minute,day=24*hour;
// From this value on, a promise needs the proof that the site has paid somebody before.
const PROOF_FROM_EUR=5;
export const CLAIM_SCHEMA=`CREATE TABLE IF NOT EXISTS address_claims(
 host TEXT PRIMARY KEY,url TEXT NOT NULL,network TEXT,amount TEXT,eur REAL,
 status TEXT NOT NULL CHECK(status IN ('skipped','sending','sent','refused','paid','unpaid')),
 reason TEXT,reply TEXT,tx TEXT,proof TEXT,checked_at INTEGER NOT NULL,next_check_at INTEGER NOT NULL,sent_at INTEGER) WITHOUT ROWID`;
const addresses=env=>({evm:/^0x[0-9a-f]{40}$/i.test(env.AION_EVM_ADDRESS??"")?env.AION_EVM_ADDRESS:null,
 solana:/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(env.AION_SOL_ADDRESS??"")?env.AION_SOL_ADDRESS:null,
 dogecoin:/^D[1-9A-HJ-NP-Za-km-z]{33}$/.test(env.AION_DOGE_ADDRESS??"")?env.AION_DOGE_ADDRESS:null});
const hostOf=url=>new URL(url).hostname.replace(/^www\./,"");
async function page(url,fetcher){
 let target=url;
 for(let hop=0;;hop++){
  const r=await fetcher(target,{redirect:"manual",headers:{Accept:"text/html,text/plain,application/json","User-Agent":"AION-Control/1.0"},signal:AbortSignal.timeout(8000)});
  if([301,302,307,308].includes(r.status)&&hop<4){
   // The same steps as the pool checks, but never away from the site.
   const to=new URL(r.headers.get("location")??"",target);
   if(to.protocol==="http:")to.protocol="https:";
   const next=poolUrl(to.href);
   if(!next||hostOf(next)!==hostOf(url))throw Error("other_site");
   target=next;continue;
  }
  if(!r.ok)throw Error("page_unavailable");
  return {url:target,raw:(await r.text()).slice(0,400000)};
 }
}
const attributes=s=>Object.fromEntries([...s.matchAll(/([a-z-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/gi)].map(m=>[m[1].toLowerCase(),m[2]??m[3]??m[4]??""]));
const wallet=/address|wallet|recipient/i;
// The one request that carries the address: a plain form with a single field, or an endpoint that the page documents.
export function requestFor(raw,base,address){
 const own=u=>{try{const x=new URL(u,base);return x.protocol==="https:"&&!x.port&&!x.username&&x.hostname===new URL(base).hostname?x.href:null}catch{return null}};
 let personal=false;
 const forms=[...raw.matchAll(/<form\b([^>]*)>([\s\S]*?)<\/form\s*>/gi)].flatMap(m=>{
  const a=attributes(m[1]),fields=[...m[2].matchAll(/<(input|textarea|select)\b([^>]*)>/gi)].map(f=>({...attributes(f[2]),tag:f[1].toLowerCase()}));
  const open=fields.filter(f=>!["hidden","submit","button","reset"].includes((f.type??"text").toLowerCase()));
  // Anything else to fill in, a tick box included, is a statement that only a person can make.
  const asks=f=>f.name&&wallet.test([f.name,f.id,f.placeholder].join(" "));
  if(open.length!==1||!asks(open[0])){personal||=open.some(asks);return []}
  const url=own(a.action||base);
  if(!url||(a.method??"").toLowerCase()!=="post")return [];
  const body=new URLSearchParams(fields.filter(f=>f.type?.toLowerCase()==="hidden"&&f.name).map(f=>[f.name,f.value??""]));
  body.set(open[0].name,address);
  return [{url,type:"application/x-www-form-urlencoded",body:body.toString()}];
 });
 if(personal)return null;
 if(forms.length===1)return forms[0];
 const body=pageText(raw),end=/\bPOST\s+(https:\/\/[^\s"'<>`]+|\/[\w./-]{2,120})/.exec(body),key=/["'](address|wallet|walletAddress|wallet_address|recipient)["']\s*:/.exec(body);
 const url=end&&own(end[1]);
 return url&&key?{url,type:"application/json",body:JSON.stringify({[key[1]]:address})}:null;
}
const chains={"etherscan.io":"ethereum","basescan.org":"base","polygonscan.com":"polygon-bor","bscscan.com":"bsc","arbiscan.io":"arbitrum-one","optimistic.etherscan.io":"optimism","gnosisscan.io":"gnosis"};
async function rpc(chain,method,params,fetcher){
 const r=await fetcher("https://"+chain+"-rpc.publicnode.com",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params}),signal:AbortSignal.timeout(8000)});
 if(!r.ok)throw Error("chain_unavailable");
 return (await r.json()).result;
}
const linked=raw=>[...raw.matchAll(/https:\/\/(?:www\.)?([a-z.]+)\/tx\/(0x[0-9a-f]{64})/gi)].map(m=>({chain:chains[m[1].toLowerCase()],tx:m[2]})).filter(x=>x.chain);
// An approval or any other event moves nothing: only a token transfer above zero does.
const moved=(l,to)=>l.topics?.[0]==="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"&&l.topics.length===3&&/^0x[0-9a-f]{1,64}$/i.test(l.data??"")&&BigInt(l.data)>0n&&(!to||l.topics[2].toLowerCase()===to);
// A payment that the site shows and the chain confirms, not older than a month.
export async function pastPayment(raw,fetcher,now){
 for(const {chain,tx} of linked(raw).slice(0,3)){
  const t=await rpc(chain,"eth_getTransactionByHash",[tx],fetcher),r=t&&await rpc(chain,"eth_getTransactionReceipt",[tx],fetcher);
  if(r?.status!=="0x1"||!(BigInt(t.value??0)>0n||r.logs?.some(l=>moved(l))))continue;
  const block=await rpc(chain,"eth_getBlockByNumber",[r.blockNumber,false],fetcher);
  if(Number(block?.timestamp)*1000>now-30*day)return chain+":"+tx;
 }
 return null;
}
// The chain of a bare transaction hash, when the page names only one.
const names={base:"base",polygon:"polygon-bor",arbitrum:"arbitrum-one",optimism:"optimism",gnosis:"gnosis",bnb:"bsc",bsc:"bsc",ethereum:"ethereum"};
const chainNamed=body=>{const found=new Set(Object.keys(names).filter(n=>new RegExp("\\b"+n+"\\b","i").test(body)).map(n=>names[n]));return found.size===1?[...found][0]:null};
// Native coins or tokens that this transaction moved to the address, after the request was sent.
export async function arrived(ref,address,sentAt,fetcher){
 const [chain,tx]=ref.split(":"),r=await rpc(chain,"eth_getTransactionReceipt",[tx],fetcher);
 if(!r)return null;
 if(r.status!=="0x1")return false;
 const block=await rpc(chain,"eth_getBlockByNumber",[r.blockNumber,false],fetcher);
 if(!(Number(block?.timestamp)*1000>=sentAt-minute))return false;
 const t=await rpc(chain,"eth_getTransactionByHash",[tx],fetcher),to="0x"+address.slice(2).toLowerCase().padStart(64,"0");
 return t?.to?.toLowerCase()===address.toLowerCase()&&BigInt(t.value??0)>0n||r.logs.some(l=>moved(l,to));
}
// Every reason not to send, checked at the source right before sending. The cheap ones come first.
export async function decide(row,address,{fetcher=fetch,now=Date.now(),rates=null}={}){
 if(!address)return {reason:"no_wallet"};
 // A small or unknown value is no obstacle: trying costs nothing. An absurd one is.
 const weigh=(a,body)=>{const w=a?worth(a,rates,0,body):{eur:null};eur=w.eur;return w.reason==="implausible_value"?w.reason:null};
 let eur=null,why=weigh(row.amount);
 if(why)return {reason:why,eur};
 try{
  const home=await page(row.url,fetcher),seen=assessPool(home.raw,home.url);
  if(seen.verdict!=="candidate")return {reason:seen.reasons[0],eur};
  // The page can have changed since the pool checks read it: what it offers now decides.
  if((why=weigh(seen.amount,seen.body)))return {reason:why,eur};
  // The rules of the site are often on a page of their own.
  const rules=[...new Set([...home.raw.matchAll(/<a\b[^>]*?\bhref\s*=\s*["']([^"']+)["'][^>]*>([\s\S]{0,200}?)<\/a>/gi)].filter(m=>/\b(?:terms|rules|conditions|faq|policy)\b/i.test(m[1]+" "+m[2]))
   .map(m=>{try{return poolUrl(new URL(m[1],home.url).href)}catch{return null}}).filter(u=>u&&hostOf(u)===hostOf(row.url)&&u!==home.url))].slice(0,3);
  const read=await Promise.all(rules.map(async u=>assessPool((await page(u,fetcher)).raw))),policies=[seen,...read].map(({body})=>body).map(t=>botsPolicy(t)?.state);
  if(policies.includes("forbidden"))return {reason:"bots_forbidden",eur};
  if(!policies.some(p=>p==="allowed"||p==="api"))return {reason:"bots_not_mentioned",eur};
  // What the rules ask counts as much as what the page asks: a deposit, an account or a human check.
  const stop=read.find(r=>["rejected","needs_human"].includes(r.verdict));
  if(stop)return {reason:stop.reasons[0],eur};
  // Only the page as it is now can describe the request: a form that changed is not filled in from memory.
  const request=requestFor(home.raw,home.url,address);
  if(!request)return {reason:"no_simple_form",eur};
  const proof=await pastPayment(home.raw,fetcher,now);
  if(!proof&&eur>=PROOF_FROM_EUR)return {reason:"no_past_payment",eur};
  return {request,proof,eur,chain:proof?.split(":")[0]??chainNamed(seen.body)};
 }catch(e){return {reason:["other_site","page_unavailable","chain_unavailable"].includes(e.message)?e.message:"page_unavailable",eur}}
}
export async function claimTick(env,{fetcher=fetch,now=Date.now()}={}){
 const db=env.DB;
 if(!db||env.AION_PAUSED==="true"||env.AION_ADDRESS_CLAIMS!=="true")return {status:"off"};
 await db.prepare(CLAIM_SCHEMA).run();
 const mine=addresses(env),out={status:"ok",checked:0,sent:0,paid:0};
 const wait=await db.prepare("SELECT * FROM address_claims WHERE status='sent' AND next_check_at<=? LIMIT 1").bind(now).first();
 if(wait)try{
  const used=wait.tx&&await db.prepare("SELECT 1 n FROM address_claims WHERE status='paid' AND tx=? AND host<>?").bind(wait.tx,wait.host).first();
  const got=used?false:wait.tx?await arrived(wait.tx,mine.evm,wait.sent_at,fetcher):null,late=now-wait.sent_at>7*day;
  await db.prepare("UPDATE address_claims SET status=?,reason=?,checked_at=?,next_check_at=? WHERE host=?").bind(got?"paid":got===false||late?"unpaid":"sent",wait.tx?null:"no_transaction_shown",now,now+6*hour,wait.host).run();
  if(got)out.paid++;
 }catch{await db.prepare("UPDATE address_claims SET next_check_at=? WHERE host=?").bind(now+hour,wait.host).run()}
 // Only pages that the pool checks accepted and that Master has neither done nor discarded.
 // Early discards were stored only as a check date that never comes.
 const rows=(await db.prepare("SELECT url,network,amount FROM pool_candidates WHERE verdict='candidate' AND choice IS NULL AND next_check_at<9000000000000000 ORDER BY value_eur IS NULL,value_eur DESC,checked_at DESC LIMIT 500").all()).results;
 const known=new Map((await db.prepare("SELECT host,url,amount,status,next_check_at FROM address_claims").all()).results.map(r=>[r.host,r]));
 const row=rows.find(r=>{const k=known.get(hostOf(r.url));return !k||k.status==="skipped"&&(k.next_check_at<=now||!k.amount&&r.amount)});
 if(!row)return out;
 const host=hostOf(row.url),address=mine[row.network]??null,d=await decide(row,address,{fetcher,now,rates:await eurRates(db,{now,fetcher})});
 out.checked=1;
 await db.prepare(`INSERT INTO address_claims(host,url,network,amount,eur,status,reason,proof,checked_at,next_check_at) VALUES(?,?,?,?,?,'skipped',?,?,?,?)
  ON CONFLICT(host) DO UPDATE SET url=excluded.url,network=excluded.network,amount=excluded.amount,eur=excluded.eur,reason=excluded.reason,proof=excluded.proof,checked_at=excluded.checked_at,next_check_at=excluded.next_check_at WHERE address_claims.status='skipped'`)
  .bind(host,row.url,row.network??null,row.amount??null,d.eur??null,d.reason??null,d.proof??null,now,now+day).run();
 if(!d.request)return {...out,reason:d.reason};
 // Reserved before the request leaves: whatever happens next, this site never gets a second one.
 if((await db.prepare("UPDATE address_claims SET status='sending',sent_at=? WHERE host=? AND status='skipped'").bind(now,host).run()).meta.changes!==1)return out;
 let status="sent",reply=null,tx=null;
 try{
  const r=await fetcher(d.request.url,{method:"POST",redirect:"manual",headers:{"Content-Type":d.request.type,Accept:"application/json,text/html","User-Agent":"AION-Control/1.0"},body:d.request.body,signal:AbortSignal.timeout(15000)});
  const raw=(await r.text()).slice(0,100000);
  reply="HTTP "+r.status+" "+pageText(raw).slice(0,300);out.sent=1;
  if(r.status>=400)status="refused";
  else{
   const hit=linked(raw)[0],bare=/0x[0-9a-f]{64}/i.exec(raw)?.[0];
   tx=hit?hit.chain+":"+hit.tx:bare&&d.chain?d.chain+":"+bare:null;
  }
 }catch{reply="nessuna risposta";out.sent=1}
 await db.prepare("UPDATE address_claims SET status=?,reply=?,tx=?,next_check_at=? WHERE host=?").bind(status,reply,tx,now+15*minute,host).run();
 return out;
}
export async function claimSnapshot(db,env={}){
 const on=env.AION_ADDRESS_CLAIMS==="true";
 try{return {available:true,on,rows:(await db.prepare("SELECT host,url,amount,eur,status,reason,reply,tx,sent_at,checked_at FROM address_claims ORDER BY status='skipped',checked_at DESC LIMIT 40").all()).results}}
 catch{return {available:false,on,rows:[]}}
}

