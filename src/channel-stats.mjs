import {CHANNELS,insightsAllowed,sentPosts} from "./buffer.mjs";
import {youtubeSnapshot} from "./youtube-public.mjs";
// The figures of each channel, read from Buffer: one list of videos and one daily line for YouTube, another for TikTok.
// Buffer refreshes them once a day and stops some weeks after a post, so every reading is kept here.
export const STATS_PATH="/api/studio/channels";
export const READ_EVERY=6*3600000,DAYS=30;
const HOUR=3600000;
// Everything belongs to one account on Buffer: another YouTube or TikTok account connected later starts from nothing.
export const STATS_SCHEMA=[
 "CREATE TABLE IF NOT EXISTS channel_posts(id TEXT PRIMARY KEY,channel TEXT NOT NULL,text TEXT NOT NULL,url TEXT,sent_at INTEGER,metrics TEXT NOT NULL DEFAULT '{}',metrics_at INTEGER,seen_at INTEGER NOT NULL) WITHOUT ROWID",
 "CREATE TABLE IF NOT EXISTS channel_days(channel TEXT NOT NULL,day TEXT NOT NULL,posts INTEGER NOT NULL,views INTEGER,PRIMARY KEY(channel,day)) WITHOUT ROWID",
 "CREATE TABLE IF NOT EXISTS channel_reads(channel TEXT PRIMARY KEY,next_at INTEGER NOT NULL,read_at INTEGER,error TEXT) WITHOUT ROWID"];
const headers={"Cache-Control":"no-store"},reply=(body,status=200)=>Response.json(body,{status,headers});
const missing=e=>/no such table/i.test(String(e?.message));
const prepare=db=>db.batch(STATS_SCHEMA.map(s=>db.prepare(s)));
const json=v=>{try{return JSON.parse(v)??{}}catch{return {}}};
const romeDay=new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Rome",year:"numeric",month:"2-digit",day:"2-digit"});
export const dayOf=t=>romeDay.format(t);
// One channel at each call, only when its reading is due.
export async function statsTick(env,{now=Date.now(),fetcher=fetch}={}){
 const db=env.DB,key=env.BUFFER_API_KEY;
 if(!db||!key||env.AION_PAUSED==="true")return {did:"nothing"};
 const due=()=>db.prepare("SELECT c.service,c.channel,c.organization,COALESCE(r.next_at,0) next_at FROM studio_channels c LEFT JOIN channel_reads r ON r.channel=c.channel WHERE c.ready=1 AND COALESCE(r.next_at,0)<=? ORDER BY next_at,c.service LIMIT 1").bind(now).first();
 let c;
 try{c=await due()}catch(e){
  if(!missing(e))throw e;
  await prepare(db);
  try{c=await due()}catch(x){if(missing(x))return {did:"nothing"};throw x} // The channels have never been looked for.
 }
 if(!c)return {did:"nothing"};
 // Whoever takes the turn moves the next reading forward: an interrupted one is tried again after an hour.
 const held=await db.prepare("INSERT INTO channel_reads(channel,next_at) VALUES(?1,?2) ON CONFLICT(channel) DO UPDATE SET next_at=?2 WHERE next_at=?3 RETURNING channel").bind(c.channel,now+HOUR,c.next_at).first();
 if(!held)return {did:"nothing"};
 const close=(next,error)=>db.prepare("UPDATE channel_reads SET next_at=?,read_at=CASE WHEN ? IS NULL THEN ? ELSE read_at END,error=? WHERE channel=?").bind(next,error,now,error,c.channel);
 try{
  const allowed=await insightsAllowed(key,c,now,fetcher),posts=await sentPosts(key,{...c,insights:allowed},fetcher);
  // The key may list the videos without being able to read their figures: the ones already read stay.
  const save=posts.map(p=>db.prepare(`INSERT INTO channel_posts VALUES(?1,?2,?3,?4,?5,?6,?7,?8) ON CONFLICT(id) DO UPDATE SET text=?3,url=?4,sent_at=?5,seen_at=?8,
   metrics=CASE WHEN ?7 IS NULL THEN metrics ELSE ?6 END,metrics_at=COALESCE(?7,metrics_at)`).bind(p.id,c.channel,p.text,p.url,p.sent_at,JSON.stringify(p.metrics),p.metrics_at,now));
  const day=db.prepare(`INSERT OR REPLACE INTO channel_days SELECT ?1,?2,COUNT(*),CASE WHEN COUNT(*)=0 THEN 0 ELSE SUM(json_extract(metrics,'$.views')) END FROM channel_posts WHERE channel=?1`).bind(c.channel,dayOf(now));
  await db.batch([...save,...(allowed?[day]:[]),close(now+READ_EVERY,allowed?null:"no_permission")]);
  return {did:"read",service:c.service,posts:posts.length,allowed};
 }catch(e){
  await close(now+(e?.later??HOUR),String(e?.message??"Lettura non riuscita").slice(0,160)).run();
  return {did:"failed",service:c.service};
 }
}
export async function statsSnapshot(env,now=Date.now()){
 const db=env.DB,from=dayOf(now-(DAYS+1)*86400000);
 const read=()=>db.batch([db.prepare("SELECT id,channel,text,url,sent_at,metrics,metrics_at FROM channel_posts ORDER BY sent_at DESC,id"),
  db.prepare("SELECT channel,day,posts,views FROM channel_days WHERE day>=? ORDER BY day").bind(from),db.prepare("SELECT * FROM channel_reads")]);
 let p,d,r;
 try{[p,d,r]=await read()}catch(e){if(!missing(e))throw e;await prepare(db);[p,d,r]=await read()}
 let names=[],titles=[];
 try{
  names=(await db.prepare("SELECT service,channel,name,ready,error,checked_at FROM studio_channels").all()).results;
  titles=(await db.prepare("SELECT json_extract(j.value,'$.id') id,e.title FROM studio_releases r JOIN studio_episodes e ON e.id=r.episode,json_each(r.posts) j WHERE json_extract(j.value,'$.id') IS NOT NULL").all()).results;
 }catch(e){if(!missing(e))throw e}
 const youtube=await youtubeSnapshot(env,now).catch(()=>null);
 return {connected:!!env.BUFFER_API_KEY,today:dayOf(now),days:DAYS,youtube,channels:CHANNELS.map(service=>{
  const c=names.find(x=>x.service===service),mine=x=>!!c?.channel&&x.channel===c.channel,k=r.results.find(mine);
  const base={service,name:c?.name??null,ready:!!c?.ready,error:c?.error??null,checked_at:c?.checked_at??null,read_at:k?.read_at??null,read_error:k?.error??null,
   daily:d.results.filter(mine).map(({day,posts,views})=>({day,posts,views})),
   posts:p.results.filter(mine).map(x=>({id:x.id,title:titles.find(t=>t.id===x.id)?.title??(x.text||"Video senza testo"),url:x.url,sent_at:x.sent_at,metrics_at:x.metrics_at,metrics:x.metrics_at?json(x.metrics):null}))};
  // YouTube pubblico ogni 3 ore (RSS, senza chiavi) preferito: upload resta manuale.
  if(service==="youtube"&&youtube?.videos?.length)return {...base,name:youtube.name??base.name,ready:true,source:youtube.source,read_at:youtube.read_at,next_at:youtube.next_at,read_error:youtube.error,
   subscribers_text:youtube.subscribers_text,subscribers_approx:youtube.subscribers_approx,daily:youtube.daily,
   posts:youtube.videos.map(v=>({id:v.id,title:v.title,url:v.url,sent_at:v.sent_at,metrics_at:youtube.read_at,metrics:v.metrics?{views:v.metrics.views,reactions:v.metrics.likes}:null}))};
  return base;
 })};
}
export async function statsRequest({env,request},now=Date.now()){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 return reply(await statsSnapshot(env,now));
}
