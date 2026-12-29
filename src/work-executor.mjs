import {solveCompany} from "./company-registry.mjs";
import {persistCandidates,candidates} from "./opportunity-store.mjs";
import {PLATFORMS,reviewOpportunities} from "./opportunity-eligibility.mjs";
// Carries an eligible job to its end: answer, proof, delivery, review, payment seen on chain.
// Runs apart from the agents' chosen task and calls no AI engine.
export const EXECUTOR_CRON="3-59/5 * * * *";
const base="https://siliconwage.com/v2/jobs/",platform="Silicon Wage";
const usdc="0x833589fcd6edb6e08f4c7c32d4f71b54bda02913",transfer="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef";
const minute=60000,hour=60*minute;
export const ORDERS_SCHEMA=`CREATE TABLE IF NOT EXISTS work_orders(
 id TEXT PRIMARY KEY,job_id TEXT NOT NULL,item_id TEXT NOT NULL,name TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('no_proof','error','ready','sending','submitted','in_review','accepted','failed','rejected','lost','paid')),
 outcome TEXT,answer TEXT,evidence TEXT,source TEXT,proof TEXT,price_minor INTEGER,
 attempts INTEGER NOT NULL DEFAULT 0,next_check_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
 prepared_at INTEGER,submitted_at INTEGER,verdict TEXT,tx TEXT)`;
const isAddress=a=>/^0x[0-9a-fA-F]{40}$/.test(a??"");
// "once" allows a single group of answers in total; "true" keeps sending; anything else never sends.
export const deliveryMode=env=>isAddress(env.AION_EVM_ADDRESS)&&["once","true"].includes(env.AION_SILICON_SUBMIT)?env.AION_SILICON_SUBMIT:"off";
async function json(url,fetcher,options={}){
 const r=await fetcher(url,{...options,redirect:"manual",signal:AbortSignal.timeout(12000),headers:{Accept:"application/json",...options.headers}});
 const text=await r.text();
 if(!r.ok)throw Object.assign(Error("HTTP "+r.status),{status:r.status,body:text.slice(0,600)});
 if(text.length>4000000)throw Error("oversize");
 return JSON.parse(text);
}
const minor=n=>typeof n==="number"&&n>0?Math.round(n*1e6):null;
const openItems=async(job,fetcher)=>{
 const raw=await json(base+job+"/input.json?open=1",fetcher),items=Array.isArray(raw)?raw:raw?.items;
 if(!Array.isArray(items))throw Error("unknown_input_schema");
 return items.filter(x=>typeof x?.id==="string"&&/^[\w-]{1,64}$/.test(x.id));
};
// The job itself says which fields an answer needs and what it pays.
export function buildItem(order,job){
 const o=(job?.outcomes??[]).find(x=>x?.id===order.outcome);
 if(!o||!minor(o.price))return null;
 const answer=JSON.parse(order.answer),evidence=JSON.parse(order.evidence),kinds=o.answer_schema?.properties?.kind?.enum;
 if(answer.kind&&Array.isArray(kinds)&&!kinds.includes(answer.kind))return null;
 const fields=o.evidence_schema?.properties;
 if(fields&&!fields.quote&&!o.evidence_schema.required?.includes("quote"))delete evidence.quote;
 return {item:{item_id:order.item_id,outcome_id:order.outcome,answer,evidence},price:minor(o.price)};
}
const includes=(v,id)=>Array.isArray(v)&&v.some(x=>x===id||x?.item_id===id||x?.id===id);
const total=v=>Array.isArray(v)?v.length:Number(v)||0;
export function verdictStatus(verdict,id,sent){
 // The open list can lag behind: these reasons mean someone else answered first, not that the answer was wrong.
 const own=Array.isArray(verdict?.items)?verdict.items.find(x=>x?.item_id===id):null;
 if(["item_in_review","item_paid"].includes(own?.reason))return "lost";
 for(const [key,status] of [["accepted","accepted"],["pending_review","in_review"],["failed","failed"]])if(includes(verdict?.[key],id)||total(verdict?.[key])===sent)return status;
 return "submitted";
}
async function prepare(db,job,items,fetcher,now,limit){
 const known=new Map((await db.prepare("SELECT item_id,status,attempts,next_check_at FROM work_orders WHERE job_id=?").bind(job).all()).results.map(r=>[r.item_id,r]));
 const due=items.filter(i=>{const k=known.get(i.id);return !k||["no_proof","error"].includes(k.status)&&k.next_check_at<=now});
 let ready=0;
 for(const item of due.slice(0,limit)){
  const attempts=(known.get(item.id)?.attempts??0)+1;
  let found=null,status="no_proof",verdict=null;
  try{found=await solveCompany(item.input,fetcher);if(found)status="ready"}
  catch(e){status="error";verdict=String(e.message).slice(0,200)}
  const next=now+(status==="error"?Math.min(6*hour,15*minute*2**Math.min(5,attempts-1)):24*hour);
  await db.prepare(`INSERT INTO work_orders(id,job_id,item_id,name,status,outcome,answer,evidence,source,proof,attempts,next_check_at,updated_at,prepared_at,verdict) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
   ON CONFLICT(id) DO UPDATE SET status=excluded.status,outcome=excluded.outcome,answer=excluded.answer,evidence=excluded.evidence,source=excluded.source,proof=excluded.proof,attempts=excluded.attempts,
   next_check_at=excluded.next_check_at,updated_at=excluded.updated_at,prepared_at=excluded.prepared_at,verdict=excluded.verdict WHERE work_orders.status IN ('no_proof','error')`)
   .bind(job+":"+item.id,job,item.id,String(item.input?.name??item.input?.symbol??"").slice(0,200),status,found?.outcome??null,found&&JSON.stringify(found.answer),found&&JSON.stringify(found.evidence),found?.source??null,found?.proof??null,attempts,next,now,found?now:null,verdict).run();
  if(found)ready++;
 }
 return {checked:Math.min(limit,due.length),ready,left:Math.max(0,due.length-limit)};
}
async function deliver(env,mode,fetcher,now){
 const db=env.DB,ready=(await db.prepare("SELECT * FROM work_orders WHERE status='ready' ORDER BY job_id,item_id LIMIT 40").all()).results;
 if(!ready.length)return 0;
 let sent=0,claimed=false;
 for(const job of [...new Set(ready.map(r=>r.job_id))].slice(0,8)){
  let rows=ready.filter(r=>r.job_id===job),spec,items;
  try{
   const open=new Set((await openItems(job,fetcher)).map(i=>i.id));
   const taken=rows.filter(r=>!open.has(r.item_id));
   if(taken.length)await db.prepare(`UPDATE work_orders SET status='lost',updated_at=? WHERE status='ready' AND id IN (${taken.map(()=>"?").join(",")})`).bind(now,...taken.map(r=>r.id)).run();
   spec=await json(base+job+".json",fetcher);
   items=rows.filter(r=>open.has(r.item_id)).map(r=>({row:r,built:buildItem(r,spec)})).filter(x=>x.built);
  }catch{continue}
  if(!items.length)continue;
  // The single authorisation is used up only now, right before the first request leaves: a crash can never cause a second group.
  if(mode==="once"&&!claimed){
   const at=new Date(now).toISOString();
   if(!(await db.prepare("INSERT OR IGNORE INTO agent_runs(id,agent,started_at,finished_at,status,summary) VALUES('silicon-single-delivery','Work Executor',?,?,'claimed','Unico invio autorizzato')").bind(at,at).run()).meta.changes)return 0;
   claimed=true;
  }
  const marks=items.map(()=>"?").join(","),ids=items.map(x=>x.row.id);
  const claim=await db.prepare(`UPDATE work_orders SET status='sending',submitted_at=?,updated_at=? WHERE status='ready' AND id IN (${marks})`).bind(now,now,...ids).run();
  if(claim.meta.changes!==items.length)continue;
  let verdict,status;
  try{
   verdict=await json(base+job+"/submit",fetcher,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({wallet:env.AION_EVM_ADDRESS,items:items.map(x=>x.built.item)})});
   sent+=items.length;
  }catch(e){
   // A refusal is final. Without an answer the outcome is unknown: it is never sent twice.
   status=e.status>=400&&e.status<500?"failed":"sending";verdict={error:e.message,detail:e.body??null};
  }
  for(const x of items)await db.prepare("UPDATE work_orders SET status=?,price_minor=?,verdict=?,next_check_at=?,updated_at=? WHERE id=?").bind(status??verdictStatus(verdict,x.row.item_id,items.length),x.built.price,JSON.stringify(verdict).slice(0,3000),now+hour,now,x.row.id).run();
  if(!status)await db.batch([
   db.prepare("UPDATE opportunities SET status='submitted' WHERE id=? AND status='eligible'").bind(platform+":"+job),
   db.prepare("UPDATE task_telemetry SET stage='submitted',started_at=COALESCE(started_at,?),completed_at=?,last_update_at=? WHERE task_id=? AND stage='eligible'").bind(new Date(rows[0].prepared_at??now).toISOString(),new Date(now).toISOString(),new Date(now).toISOString(),platform+":"+job)
  ]);
 }
 return sent;
}
// USDC that really reached the address in this transaction. Read only.
export async function received(tx,address,fetcher=fetch){
 if(!/^0x[0-9a-f]{64}$/i.test(tx??"")||!isAddress(address))return 0;
 const r=(await json("https://base-rpc.publicnode.com",fetcher,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({jsonrpc:"2.0",id:1,method:"eth_getTransactionReceipt",params:[tx]})})).result;
 if(!r)throw Error("receipt_unavailable");
 if(r.status!=="0x1")return 0;
 const to="0x"+address.slice(2).toLowerCase().padStart(64,"0");
 return r.logs.filter(l=>l.address.toLowerCase()===usdc&&l.topics?.[0]===transfer&&l.topics[2]?.toLowerCase()===to).reduce((n,l)=>n+Number(BigInt(l.data)),0);
}
async function follow(env,fetcher,now){
 const db=env.DB,due=await db.prepare("SELECT job_id FROM work_orders WHERE status IN ('sending','submitted','in_review','accepted') AND next_check_at<=? ORDER BY next_check_at LIMIT 1").bind(now).first();
 if(!due)return 0;
 const job=due.job_id,rows=(await db.prepare("SELECT * FROM work_orders WHERE job_id=? AND status IN ('sending','submitted','in_review','accepted')").bind(job).all()).results;
 await db.prepare("UPDATE work_orders SET next_check_at=? WHERE job_id=? AND status IN ('sending','submitted','in_review','accepted')").bind(now+hour,job).run();
 const spec=await json(base+job+".json",fetcher),results=Array.isArray(spec.results)?spec.results:[];
 const rep=await json("https://siliconwage.com/v2/wallets/"+env.AION_EVM_ADDRESS+"/reputation",fetcher).catch(()=>null);
 let paid=0;
 for(const row of rows){
  // The register does not say who answered: only a transfer to the address proves it was AION.
  const mine=results.filter(r=>r?.item_id===row.item_id&&r.outcome_id===row.outcome);
  let status=row.status,tx=null;
  for(const r of mine){
   if(!r.tx||tx)continue;
   const amount=await received(r.tx,env.AION_EVM_ADDRESS,fetcher);
   if(!amount){status="lost";continue}
   status="paid";tx=r.tx;paid++;
   await db.batch([
    db.prepare("INSERT OR IGNORE INTO payments(id,opportunity_id,amount_minor,currency,evidence_ref,verified_at) VALUES(?,?,?,'USDC',?,?)").bind("base:"+tx.toLowerCase(),platform+":"+job,amount,"https://basescan.org/tx/"+tx.toLowerCase(),new Date(now).toISOString()),
    db.prepare("UPDATE opportunities SET status='paid' WHERE id=?").bind(platform+":"+job),
    db.prepare("UPDATE task_telemetry SET stage='paid',paid_at=?,last_update_at=?,evidence_ref=? WHERE task_id=?").bind(new Date(now).toISOString(),new Date(now).toISOString(),"https://basescan.org/tx/"+tx.toLowerCase(),platform+":"+job)
   ]);
  }
  if(status===row.status&&mine.some(r=>!r.tx)&&rep?.accepted>0)status="accepted";
  else if(status===row.status&&!mine.length&&results.some(r=>r?.item_id===row.item_id))status="lost";
  if(status!==row.status)await db.prepare("UPDATE work_orders SET status=?,tx=?,updated_at=? WHERE id=?").bind(status,tx,now,row.id).run();
 }
 return paid;
}
export async function executorTick(env,{fetcher=fetch,now=Date.now(),limit=6}={}){
 const db=env.DB;
 if(!db||env.AION_PAUSED==="true")return {status:"paused"};
 await db.prepare(ORDERS_SCHEMA).run();
 // Stopped by Master: no new job is read or prepared. Only a delivery made before can still be followed to its payment.
 if(env.AION_SILICON_SUBMIT==="follow"){
  let paid=0,errors=0;
  if(isAddress(env.AION_EVM_ADDRESS))try{paid=await follow(env,fetcher,now)}catch{errors=1}
  return {status:"stopped",paid,errors};
 }
 // New jobs enter the register even while the agents work on something else.
 const feed=await json(PLATFORMS[platform].feed,fetcher).catch(()=>null);
 const listed=[{name:platform,url:"https://siliconwage.com/jobs",data:feed}];
 // Others answer within minutes: a new job is checked in the same run that finds it.
 if(feed&&candidates(listed).length&&(await persistCandidates(db,"Crypto Work",listed)).inserted)await reviewOpportunities(env,{fetcher,now,issues:0});
 const jobs=(await db.prepare("SELECT substr(id,14) job FROM opportunities WHERE id LIKE 'Silicon Wage:%' AND status IN ('eligible','submitted','paid') ORDER BY id LIMIT 12").all()).results.map(r=>r.job).filter(j=>/^\w{1,64}$/.test(j));
 const out={status:"ok",checked:0,ready:0,left:0,errors:0,sent:0,paid:0};
 for(const job of jobs){
  if(out.checked>=limit){out.left++;continue}
  try{const r=await prepare(db,job,await openItems(job,fetcher),fetcher,now,limit-out.checked);out.checked+=r.checked;out.ready+=r.ready;out.left+=r.left}catch{out.errors++}
 }
 const mode=deliveryMode(env);
 if(mode!=="off")out.sent=await deliver(env,mode,fetcher,now);
 if(isAddress(env.AION_EVM_ADDRESS))try{out.paid=await follow(env,fetcher,now)}catch{out.errors++}
 return out;
}
export async function ordersSnapshot(db,env={}){
 try{
  const [counts,rows]=await Promise.all([
   db.prepare("SELECT status,COUNT(*) count FROM work_orders GROUP BY status").all(),
   db.prepare("SELECT job_id,name,status,outcome,source,proof,evidence,price_minor,prepared_at,submitted_at,tx FROM work_orders WHERE status NOT IN ('no_proof','error') ORDER BY updated_at DESC LIMIT 40").all()
  ]);
  return {available:true,mode:env.AION_SILICON_SUBMIT==="follow"?"stopped":deliveryMode(env),counts:counts.results,rows:rows.results.map(({evidence,...r})=>({...r,evidence:JSON.parse(evidence??"null")?.url??null}))};
 }catch{return {available:false,mode:deliveryMode(env),counts:[],rows:[]}}
}

