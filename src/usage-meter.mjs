// What AION really consumes. Every D1 answer says how many rows it read and wrote: these are added up per job and day,
// next to the limits of the free plan, so that the system slows down before Cloudflare stops it.
// Limits: https://developers.cloudflare.com/d1/platform/limits/ and /d1/platform/pricing/ (read 2026-12-24).
export const FREE=Object.freeze({rows_read:5000000,rows_written:100000,queries_per_run:50});
// Runs of each clock in a whole day. Three minutes of every hour belong to the lessons, the self-care and the review instead of the pools.
// Conservative daily pacing for the Paid plan; 31 days remain below 80% of included D1 rows.
// This is an application guard, not an account-wide billing cap.
export const PAID=Object.freeze({rows_read:Math.floor(25000000000/31),rows_written:Math.floor(50000000/31),queries_per_run:50});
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
 try{return await work({...env,DB:db})}finally{await saveUsage(env.DB,job,db.used,now)}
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
// Beyond 80% of a daily allowance the repeated searches stop until midnight UTC; deliveries and payments go on.
export async function nearLimit(db,now=Date.now(),share=.8,plan="free"){
 const limits=plan==="paid"?PAID:FREE;
 const {today:t}=await usageSnapshot(db,now,1);
 if(plan==="paid"){
  try{
   const m=await db.prepare("SELECT COALESCE(SUM(rows_read),0) AS r, COALESCE(SUM(rows_written),0) AS w, COALESCE(SUM(runs),0) AS runs FROM usage_daily WHERE day>=? AND day<=?").bind(today(now).slice(0,7)+"-01",today(now)).first();
   // 100 ms configured CPU ceiling per counted invocation: conservative estimate, not billed CPU telemetry.
   if(!m||m.r>=share*25000000000||m.w>=share*50000000||m.runs>=Math.floor(share*30000000/100))return true;
  }catch{return true}
 }
 return !!t&&(t.rows_read>=share*limits.rows_read||t.rows_written>=share*limits.rows_written);
}
