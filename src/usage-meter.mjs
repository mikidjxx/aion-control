// What AION really consumes. Every D1 answer says how many rows it read and wrote: these are added up per job and day,
// next to the limits of the free plan, so that the system slows down before Cloudflare stops it.
// Limits: https://developers.cloudflare.com/d1/platform/limits/ and /d1/platform/pricing/ (read 2026-12-24).
export const FREE=Object.freeze({rows_read:5000000,rows_written:100000,queries_per_run:50});
// Runs of each clock in a whole day. Three minutes of every hour belong to the lessons, the self-care and the review instead of the pools.
// Conservative daily pacing for the Paid plan; 31 days remain below 80% of included D1 rows.
// This is an application guard, not an account-wide billing cap.
export const PAID=Object.freeze({rows_read:Math.floor(25000000000/31),rows_written:Math.floor(50000000/31),queries_per_run:50});
// 32 UTC date buckets conservatively cover a subscription cycle of up to 31 days, including partial boundary dates.
export const PAID_WINDOW=Object.freeze({days:32,rows_read:25000000000,rows_written:50000000,requests:10000000,cpu_ms:30000000,cpu_per_run:100,storage_bytes:4000000000});
export const DAILY_RUNS=Object.freeze({agents:288,radar:288,executor:288,manager:288,pools:1368});
export const USAGE_SCHEMA=`CREATE TABLE IF NOT EXISTS usage_daily(
 day TEXT NOT NULL,job TEXT NOT NULL,runs INTEGER NOT NULL,queries INTEGER NOT NULL,max_queries INTEGER NOT NULL,
 rows_read INTEGER NOT NULL,rows_written INTEGER NOT NULL,PRIMARY KEY(day,job)) WITHOUT ROWID`;
const native=Symbol("native statement");
export const today=now=>new Date(now).toISOString().slice(0,10);
// The same interface as D1. A batch counts as one query, as in Cloudflare's own limit.
export function meter(db){
 const used={queries:0,rows_read:0,rows_written:0};
 const count=r=>{
  used.rows_read+=Number(r?.meta?.rows_read)||0;used.rows_written+=Number(r?.meta?.rows_written)||0;
  return r;
 };
 const wrap=statement=>({
  [native]:statement,
  bind:(...values)=>wrap(statement.bind(...values)),
  run:async()=>{used.queries++;return count(await statement.run())},
  all:async()=>{used.queries++;return count(await statement.all())},
  // first() has no measurements of its own, so the same query goes through all().
  first:async column=>{used.queries++;const row=count(await statement.all()).results?.[0]??null;return row&&column!==undefined?row[column]??null:row},
  raw:options=>{used.queries++;return statement.raw(options)}
 });
 return {used,prepare:sql=>wrap(db.prepare(sql)),exec:sql=>{used.queries++;return db.exec(sql)},
  async batch(list){used.queries++;const results=await db.batch(list.map(s=>s[native]??s));results.forEach(count);return results}};
}
export async function saveUsage(db,job,used,now=Date.now()){
 // Count invocations even when no application query was issued.
 if(!used.queries)used={...used,queries:0};
 const save=()=>db.prepare(`INSERT INTO usage_daily VALUES(?,?,1,?,?,?,?) ON CONFLICT(day,job) DO UPDATE SET runs=runs+1,queries=queries+excluded.queries,
  max_queries=MAX(max_queries,excluded.max_queries),rows_read=rows_read+excluded.rows_read,rows_written=rows_written+excluded.rows_written`)
  .bind(today(now),job,used.queries+1,used.queries+1,used.rows_read,used.rows_written+1).run();
 try{await save()}catch{
  try{await db.prepare(USAGE_SCHEMA).run();await save()}
  catch{console.warn("usage_not_saved",job,JSON.stringify(used))} // Most likely this run already used all its queries.
 }
}
// Runs a job with a counted database, whatever its outcome.
export async function metered(env,job,work,now){
 if(!env.DB)return work(env);
 const db=meter(env.DB);
 try{return await work({...env,DB:db})}finally{if(!db.used.skipSave)await saveUsage(env.DB,job,db.used,now)}
}
export async function usageSnapshot(db,now=Date.now(),days=7){
 try{
  const rows=(await db.prepare("SELECT * FROM usage_daily WHERE day>? ORDER BY day DESC,rows_read DESC").bind(today(now-days*86400000)).all()).results??[];
  const jobs=rows.filter(r=>r.day===today(now)),sum=(list,key)=>list.reduce((n,r)=>n+r[key],0);
  return {limits:FREE,jobs,today:!jobs.length?null:{rows_read:sum(jobs,"rows_read"),rows_written:sum(jobs,"rows_written"),max_queries:Math.max(0,...jobs.map(r=>r.max_queries))},
   days:[...new Set(rows.map(r=>r.day))].map(day=>({day,rows_read:sum(rows.filter(r=>r.day===day),"rows_read"),rows_written:sum(rows.filter(r=>r.day===day),"rows_written"),
    whole:Object.entries(DAILY_RUNS).every(([job,due])=>rows.some(r=>r.day===day&&r.job===job&&r.runs>=.95*due)),max_queries:Math.max(...rows.filter(r=>r.day===day).map(r=>r.max_queries))}))};
 }catch{return {limits:FREE,jobs:[],today:null,days:[]}} // Nothing has been measured yet.
}
// The last query's size_after is actual bound-D1 storage, not the sum of all account databases.
// Counters cover measured AION workloads only; no invoice/Cloudflare account-wide CPU telemetry.
export async function paidBudgetSnapshot(db,now=Date.now(),share=.8){
 const day=today(now),from=today(now-(PAID_WINDOW.days-1)*86400000);
 const limits={rows_read:Math.floor(share*PAID_WINDOW.rows_read),rows_written:Math.floor(share*PAID_WINDOW.rows_written),requests:Math.floor(share*PAID_WINDOW.requests),cpu_ms:Math.floor(share*PAID_WINDOW.cpu_ms),storage_bytes:PAID_WINDOW.storage_bytes,daily_read:Math.floor(share*PAID.rows_read),daily_written:Math.floor(share*PAID.rows_written)};
 const unavailable={plan:"paid",from,to:day,limits,used:null,paused:true,reasons:["telemetry_unavailable"],scope:"aion_bound_database_and_metered_invocations"};
 try{
  const result=await db.prepare(`SELECT COALESCE(SUM(rows_read),0) AS r,COALESCE(SUM(rows_written),0) AS w,COALESCE(SUM(runs),0) AS runs,
   COALESCE(SUM(CASE WHEN day=? THEN rows_read ELSE 0 END),0) AS dr,
   COALESCE(SUM(CASE WHEN day=? THEN rows_written ELSE 0 END),0) AS dw
   FROM usage_daily WHERE day>=? AND day<=?`).bind(day,day,from,day).all();
  const m=result.results?.[0],size=result.meta?.size_after;
  const valid=n=>Number.isSafeInteger(n)&&n>=0;
  if(!m||![m.r,m.w,m.runs,m.dr,m.dw].every(valid))return unavailable;
  const used={rows_read:m.r,rows_written:m.w,requests_estimate:m.runs,cpu_ms_estimate:m.runs*PAID_WINDOW.cpu_per_run,storage_bytes:valid(size)?size:null,daily_read:m.dr,daily_written:m.dw};
  const reasons=[];
  if(used.storage_bytes===null)reasons.push("storage_unverified");
  else if(used.storage_bytes>=limits.storage_bytes)reasons.push("storage_limit");
  if(used.rows_read>=limits.rows_read)reasons.push("rows_read_limit");
  if(used.rows_written>=limits.rows_written)reasons.push("rows_written_limit");
  if(used.requests_estimate>=limits.requests)reasons.push("requests_limit");
  if(used.cpu_ms_estimate>=limits.cpu_ms)reasons.push("cpu_estimate_limit");
  if(used.daily_read>=limits.daily_read||used.daily_written>=limits.daily_written)reasons.push("daily_d1_limit");
  return {...unavailable,used,paused:reasons.length>0,reasons};
 }catch{return unavailable;}
}
// Beyond 80% of a daily free allowance, repeated searches pause until midnight UTC.
export async function nearLimit(db,now=Date.now(),share=.8,plan="free"){
 if(plan==="paid")return (await paidBudgetSnapshot(db,now,share)).paused;
 const {today:t}=await usageSnapshot(db,now,1);
 return !!t&&(t.rows_read>=share*FREE.rows_read||t.rows_written>=share*FREE.rows_written);
}
