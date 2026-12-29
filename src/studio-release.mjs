import {videoCapacity,CLIP_BUDGET,FILM_BUDGET} from "./studio-kv-budget.mjs";
import {CHANNELS,channelsOf,uploadVideo,assetState,createPost,postState,existingYouTubePost} from "./buffer.mjs";
// The way out of the studio. A finished episode waits here until Master has watched it in the control centre: only an episode
// approved there, and only the very file that was watched, goes to YouTube and TikTok (Master, 2026-12-27). Nothing here approves by itself.
export const RELEASE_PATH="/api/studio/release",VIDEO_PATH="/api/studio/video/";
// Whole videos are kept in Workers KV in parts of 5 MiB. The free gigabyte is never exceeded: more would be billed on the paid plan.
export const PART_BYTES=5*1048576,MOST_BYTES=100*1048576,STORE_BYTES=FILM_BUDGET;
// Master, 27 December 2026: a video every six hours. Each channel has its own rhythm, because Buffer's free plan sends one Short
// a day to YouTube. There the hour more is for the time Buffer takes to publish.
export const GAPS={youtube:25*3600000,tiktok:6*3600000},KEEP=7*86400000;
const MINUTE=60000,HOUR=60*MINUTE;
export const RELEASE_SCHEMA=[
 `CREATE TABLE IF NOT EXISTS studio_releases(episode INTEGER PRIMARY KEY,version TEXT NOT NULL,bytes INTEGER NOT NULL,got INTEGER NOT NULL DEFAULT 0,seconds REAL,credits TEXT NOT NULL DEFAULT '',
 state TEXT NOT NULL CHECK(state IN ('loading','waiting','approved','sending','published','rejected','failed')),stored INTEGER NOT NULL DEFAULT 1,note TEXT,asset TEXT,asset_ready INTEGER NOT NULL DEFAULT 0,posts TEXT NOT NULL DEFAULT '{}',
 tries INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL DEFAULT 0,error TEXT,decided_at INTEGER,started_at INTEGER,updated_at INTEGER NOT NULL)`,
 "CREATE TABLE IF NOT EXISTS studio_channels(service TEXT PRIMARY KEY,channel TEXT,organization TEXT,name TEXT,ready INTEGER NOT NULL,error TEXT,checked_at INTEGER NOT NULL) WITHOUT ROWID"];
const json=(v,or)=>{try{return JSON.parse(v)??or}catch{return or}};
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const headers={"Cache-Control":"no-store"},reply=(body,status=200)=>Response.json(body,{status,headers});
const missing=e=>/no such table/i.test(String(e?.message));
const prepare=db=>db.batch(RELEASE_SCHEMA.map(s=>db.prepare(s)));
const partsOf=bytes=>Math.ceil(bytes/PART_BYTES);
const keyOf=(version,part)=>"video/"+version+"/"+part;
const hex=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,"0")).join("");
// --- The texts that go out -----------------------------------------------------------------------------------------
// They are shown to Master before the approval, exactly as they are sent.
export function releaseTexts(release,{number=null,season=false,credits=""}={}){
 const clean=s=>String(s??"").replace(/[<>]/g,"").trim(),tags=[...new Set((release?.hashtag??[]).map(clean).filter(t=>/^#[\p{L}\p{N}_]+$/u.test(t)))];
 const tail=season&&number?" | Episodio "+number:"",title=clean(release?.titolo).slice(0,100-tail.length).trim()+tail;
 const credit=clean(credits),caption=clean(release?.didascalia),used=caption.match(/#[\p{L}\p{N}_]+/gu)??[];
 // TikTok accepts five hashtags at most through Buffer.
 const more=tags.filter(t=>!used.some(u=>u.toLowerCase()===t.toLowerCase())).slice(0,Math.max(0,5-used.length)).join(" ");
 const ai=text=>/\bIA\b/.test(text.replace(/#\S+/g,""))?"":"Immagini e voci create con l'IA.";
 const lines=a=>a.filter(Boolean).join("\n\n");
 return {youtube:{title,text:lines([clean(release?.descrizione),ai(clean(release?.descrizione)),credit,tags.join(" ")]).slice(0,4500)},
  tiktok:{text:lines([caption,ai(caption),credit,more]).slice(0,2200)}};
}
const textsOf=row=>releaseTexts(json(row.release,{}),{number:row.number,season:row.kind==="season",credits:row.credits??""});
const EPISODE="json_extract(e.body,'$.uscita') release,json_extract(e.body,'$.numero') number,(SELECT kind FROM studio_stories s WHERE s.id=json_extract(e.body,'$.storia')) kind,json_extract(e.body,'$.presentazione') presentation,e.title";
// When each channel last received a video. What a channel refused did not go out.
const LAST="SELECT p.key service,MAX(json_extract(p.value,'$.at')) at FROM studio_releases r,json_each(r.posts) p WHERE json_extract(p.value,'$.state') NOT IN ('error','deferred') GROUP BY p.key";
const slotsOf=last=>Object.fromEntries(CHANNELS.map(s=>[s,(last.find(x=>x.service===s)?.at??-GAPS[s])+GAPS[s]]));
// The order in which videos reach every channel: presentations first, then the episodes by number.
const inOrder=(a,b)=>!a.presentation-!b.presentation||(a.episode??a.id)-(b.episode??b.id);
// A confirmed daily quota refusal never created a post. Unknown outcomes still require the owner.
// Buffer resets its shared YouTube limit at midnight Pacific; wait ten extra minutes for propagation.
const DAILY_YOUTUBE= /maximum number of posts YouTube allows in a day\s*\((\d+)\)/i;
const pacificHour=new Intl.DateTimeFormat("en-US",{timeZone:"America/Los_Angeles",hour:"2-digit",hourCycle:"h23"});
export function youtubeRetryAt(error,at){
 const limit=DAILY_YOUTUBE.exec(String(error??""));
 if(!limit||!Number.isFinite(at)||at<0)return null;
 if(Number(limit[1])!==0)return at+GAPS.youtube;
 const day=Math.floor(at/(24*HOUR))*24*HOUR;
 for(let d=0;d<3;d++)for(const h of [7,8]){
  const t=day+d*24*HOUR+h*HOUR+10*MINUTE;
  if(t>at&&pacificHour.format(new Date(t))==="00")return t;
 }
 return at+25*HOUR;
}
const deferredYouTube=(posts,at=null)=>{
 const p=posts.youtube;
 if(p?.state!=="error")return false;
 const retry_at=youtubeRetryAt(p.error,at??p.at);
 if(retry_at===null)return false;
 posts.youtube={...p,state:"deferred",retry_at};
 return true;
};
const needsPost=p=>!p||p.state==="deferred";

// --- The file ------------------------------------------------------------------------------------------------------
// A player cannot send the dashboard's key, so it gets an address with its own signature, valid for a few hours and for one file.
async function signature(secret,version,bytes,until){
 const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
 return hex(await crypto.subtle.sign("HMAC",key,new TextEncoder().encode(["aion-video",version,bytes,until].join(":"))));
}
export const videoLink=async(secret,{version,bytes},until)=>VIDEO_PATH+version+".mp4?n="+bytes+"&e="+until+"&s="+await signature(secret,version,bytes,until);
// The same address for hours: a page that redraws itself keeps the video it is playing.
const viewUntil=now=>(Math.floor(now/(6*HOUR))+2)*6*HOUR;
export async function serveVideo({env,request},now=Date.now()){
 const url=new URL(request.url),version=/^([0-9a-f]{32})\.mp4$/.exec(url.pathname.slice(VIDEO_PATH.length))?.[1],bytes=Number(url.searchParams.get("n")),until=Number(url.searchParams.get("e"));
 const plain=(status,more={})=>new Response(null,{status,headers:{...headers,...more}});
 if(!["GET","HEAD"].includes(request.method))return plain(405);
 if(!env.AION_VIEW_TOKEN||!env.VIDEO||!version||!Number.isSafeInteger(bytes)||bytes<1||bytes>MOST_BYTES||!(until>now))return plain(404);
 const given=url.searchParams.get("s")??"",right=await signature(env.AION_VIEW_TOKEN,version,bytes,until);
 let wrong=given.length^right.length;for(let i=0;i<right.length;i++)wrong|=given.charCodeAt(i)^right.charCodeAt(i);
 if(wrong)return plain(404);
 let from=0,to=bytes-1,status=200;
 const range=/^bytes=(\d*)-(\d*)$/.exec(request.headers.get("Range")??"");
 if(range&&(range[1]||range[2])){
  if(range[1]){from=Number(range[1]);if(range[2])to=Math.min(to,Number(range[2]))}else from=Math.max(0,bytes-Number(range[2]));
  if(from>to)return plain(416,{"Content-Range":"bytes */"+bytes});
  status=206;
 }
 const length=to-from+1,out={"Content-Type":"video/mp4","Content-Length":String(length),"Accept-Ranges":"bytes","Cache-Control":"private, max-age=3600",...(status===206?{"Content-Range":"bytes "+from+"-"+to+"/"+bytes}:{})};
 if(request.method==="HEAD")return new Response(null,{status,headers:out});
 const load=part=>env.VIDEO.get(keyOf(version,part),"arrayBuffer");
 let at=from,next=await load(Math.floor(at/PART_BYTES));
 if(!next)return plain(404);
 const body=new ReadableStream({async pull(c){
  const part=Math.floor(at/PART_BYTES),data=next??await load(part);next=null;
  if(!data)return c.error(Error("missing_part"));
  const start=at-part*PART_BYTES,end=Math.min(data.byteLength,to+1-part*PART_BYTES);
  if(end<=start)return c.error(Error("short_part"));
  c.enqueue(new Uint8Array(data,start,end-start));at+=end-start;
  if(at>to)c.close();
 }},{highWaterMark:0});
 // Workers sends the length of a stream only through its own class.
 return new Response(typeof FixedLengthStream==="function"?body.pipeThrough(new FixedLengthStream(length)):body,{status,headers:out});
}
const forget=(env,row)=>Promise.all(Array.from({length:partsOf(row.bytes)},(_,i)=>env.VIDEO.delete(keyOf(row.version,i))));
// Out already on a channel, or perhaps: a new file would go out there a second time.
const OUT="EXISTS(SELECT 1 FROM json_each(studio_releases.posts) p WHERE json_extract(p.value,'$.state')<>'error')";
// The workshop announces the finished file, then sends its parts. A file that was approved or sent is never replaced.
export async function openVideo(env,x,now=Date.now()){
 const db=env.DB;
 if(!env.VIDEO)return reply({error:"No video store"},503);
 if(!Number.isInteger(x.episode)||!Number.isSafeInteger(x.bytes)||x.bytes<1000||x.bytes>MOST_BYTES||!(x.seconds>=3&&x.seconds<=180))return reply({error:"Invalid video"},400);
 await prepare(db);
 const [e,old,sum]=await db.batch([db.prepare("SELECT stage FROM studio_episodes WHERE id=?").bind(x.episode),db.prepare(`SELECT version,bytes,state,stored,${OUT} out FROM studio_releases WHERE episode=?`).bind(x.episode),
  db.prepare("SELECT COALESCE(SUM(bytes),0) n FROM studio_releases WHERE stored=1 AND episode<>?").bind(x.episode)]);
 if(e.results[0]?.stage!=="ready")return reply({error:"Not a finished episode"},409);
 const was=old.results[0];
 if(["approved","sending","published"].includes(was?.state)||was?.out)return reply({error:"Already approved"},409);
 const capacity=await videoCapacity(env,now);
 if(!capacity.available||capacity.clipBytes+capacity.unknownClips>CLIP_BUDGET||capacity.filmBytes+capacity.unknownFilms+x.bytes>STORE_BYTES)return reply({error:"Video store full or inventory unavailable"},507);
 const version=hex(crypto.getRandomValues(new Uint8Array(16)));
 const row=await db.prepare(`INSERT INTO studio_releases(episode,version,bytes,seconds,credits,state,updated_at) SELECT ?,?,?,?,?,'loading',? WHERE (SELECT COALESCE(SUM(bytes),0) FROM studio_releases WHERE stored=1)+?<=? ON CONFLICT(episode) DO UPDATE SET version=excluded.version,bytes=excluded.bytes,got=0,seconds=excluded.seconds,
  credits=excluded.credits,state='loading',stored=1,asset=NULL,asset_ready=0,posts='{}',tries=0,next_at=0,error=NULL,decided_at=NULL,started_at=NULL,updated_at=excluded.updated_at WHERE state NOT IN ('approved','sending','published') AND NOT ${OUT} AND studio_releases.version=? RETURNING version`)
  .bind(x.episode,version,x.bytes,x.seconds,word(x.credits,300),now,x.bytes,STORE_BYTES-capacity.unknownFilms,was?.version??"").first();
 if(!row)return reply({error:"Storage reservation unavailable or release changed"},409);
 if(was?.stored)await forget(env,was);
 return reply({version,part_bytes:PART_BYTES,parts:partsOf(x.bytes)});
}
export async function receivePart({env,request},now=Date.now()){
 const q=new URL(request.url).searchParams,episode=Number(q.get("episode")),part=Number(q.get("part")),version=q.get("version");
 const row=await env.DB.prepare("SELECT version,bytes,state FROM studio_releases WHERE episode=?").bind(episode).first();
 // The answer to the last part got lost and the part came again: the file is already whole.
 if(row?.state==="waiting"&&row.version===version)return reply({state:"waiting"});
 if(!env.VIDEO||row?.state!=="loading"||row.version!==version)return reply({error:"Not waiting for this video"},409);
 const parts=partsOf(row.bytes),size=part===parts-1?row.bytes-PART_BYTES*(parts-1):PART_BYTES;
 if(!Number.isInteger(part)||part<0||part>=parts||Number(request.headers.get("Content-Length"))!==size)return reply({error:"Invalid part"},400);
 const data=await request.arrayBuffer();
 if(data.byteLength!==size)return reply({error:"Invalid part"},400);
 await env.VIDEO.put(keyOf(version,part),data);
 // One bit for each part: the episode reaches Master only when the file is whole.
 const all=2**parts-1,r=await env.DB.prepare("UPDATE studio_releases SET got=got|?,state=CASE WHEN got|?=? THEN 'waiting' ELSE state END,updated_at=? WHERE episode=? AND version=? AND state='loading' RETURNING state").bind(2**part,2**part,all,now,episode,version).first();
 return reply({state:r?.state??"waiting"});
}
// --- The dashboard -------------------------------------------------------------------------------------------------
const publicPosts=v=>Object.fromEntries(Object.entries(json(v,{})).map(([k,p])=>[k,{state:p.state,url:p.url??null,error:p.error??null,retry_at:p.retry_at??null}]));
export async function releaseSnapshot(env,now=Date.now()){
 const db=env.DB,read=()=>db.batch([
  db.prepare(`SELECT e.id,${EPISODE},r.version,r.bytes,r.got,r.seconds,r.credits,r.state,r.stored,r.note,r.posts,r.error,r.decided_at,r.started_at,r.updated_at FROM studio_episodes e LEFT JOIN studio_releases r ON r.episode=e.id WHERE e.stage='ready' ORDER BY presentation IS NULL,e.id DESC LIMIT 24`),
  db.prepare("SELECT service,name,ready,error,checked_at FROM studio_channels"),
  db.prepare(LAST),db.prepare("SELECT COALESCE(SUM(bytes),0) n FROM studio_releases WHERE stored=1")]);
 let e,c,l,s;
 try{[e,c,l,s]=await read()}catch(x){if(!missing(x))throw x;await prepare(db);try{[e,c,l,s]=await read()}catch(y){if(!missing(y))throw y;return {available:false}}}
 for(const x of e.results){
  // Recover the exact refusal already recorded by earlier versions. Never reopen other failed films.
  if(x.stored&&x.decided_at!=null&&["sending","failed"].includes(x.state)){
   const posts=json(x.posts,{});
   if(deferredYouTube(posts)){x.posts=JSON.stringify(posts);x.state="sending"}
  }
 }
 const slots=slotsOf(l.results),planned=new Map();
 for(const x of e.results.filter(x=>["approved","sending"].includes(x.state)).sort(inOrder)){
  const posts=json(x.posts,{}),plan={};
  for(const service of CHANNELS)if(needsPost(posts[service])){plan[service]=Math.max(now,slots[service],posts[service]?.retry_at??0);slots[service]=plan[service]+GAPS[service]}
  planned.set(x.id,plan);
 }
 const channels=CHANNELS.map(service=>{const x=c.results.find(y=>y.service===service);return {service,name:x?.name??null,ready:!!x?.ready,error:x?.error??null,checked_at:x?.checked_at??null}});
 return {available:true,connected:!!env.BUFFER_API_KEY,channels,tiktok_hours:GAPS.tiktok/HOUR,store:{used:s.results[0].n,limit:STORE_BYTES},
  items:await Promise.all(e.results.map(async x=>({episode:x.id,title:x.title,presentation:!!x.presentation,state:x.state??"missing",version:x.version,bytes:x.bytes,seconds:x.seconds,note:x.note,error:x.error,decided_at:x.decided_at,updated_at:x.updated_at,
   posts:publicPosts(x.posts),texts:textsOf(x),plan:planned.get(x.id)??{},
   src:x.stored&&!["loading",null].includes(x.state)&&env.AION_VIEW_TOKEN?await videoLink(env.AION_VIEW_TOKEN,x,viewUntil(now)):null})))};
}
// What Master may decide. Every decision names the file that was watched: if it changed in the meantime, nothing happens.
const DECISIONS={
 approve:["state='approved',decided_at=?1,next_at=0,tries=0,error=NULL","state='waiting' AND stored=1"],
 reject:["state='rejected',decided_at=?1,note=?4","state IN ('waiting','approved')"],
 withdraw:["state='waiting',decided_at=NULL,note=NULL","(state='approved' OR state='rejected' AND stored=1)"],
 // Only what did not go out is sent again, with a new upload: Buffer deletes the files it did not use.
 // One channel may fail while the video still waits for its turn on the other; not while a turn of the clock holds the row, which would
 // write its own copy of the posts over the decision. A turn lasts four minutes at most: a later date is only a wait.
 retry:["state='sending',asset=NULL,asset_ready=0,next_at=0,tries=0,error=NULL,posts=(SELECT COALESCE(json_group_object(key,json(value)),'{}') FROM json_each(posts) WHERE json_extract(value,'$.state') NOT IN ('error','unsure'))",`(state='failed' OR state='sending' AND (next_at<=?1 OR updated_at<=?1-${4*MINUTE}) AND EXISTS(SELECT 1 FROM json_each(posts) WHERE json_extract(value,'$.state') IN ('error','unsure'))) AND stored=1`]};
export async function decide(db,x,now=Date.now()){
 if(!Object.hasOwn(DECISIONS,x?.action??"")||!Number.isInteger(x.episode)||!/^[0-9a-f]{32}$/.test(x.version??""))throw Error("Invalid decision");
 const [set,when]=DECISIONS[x.action],note=x.action==="reject"?[word(x.note,400)||null]:[];
 const row=await db.prepare(`UPDATE studio_releases SET ${set},updated_at=?1 WHERE episode=?2 AND version=?3 AND ${when} RETURNING state`).bind(now,x.episode,x.version,...note).first();
 if(!row)throw Error("Changed meanwhile");
 // The channels are looked at again at once, in case they have just been connected.
 if(x.action==="approve"||x.action==="retry")await db.prepare("UPDATE studio_channels SET checked_at=0 WHERE ready=0").run();
}
export async function releaseRequest({env,request},now=Date.now()){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 if(request.method==="GET")return reply(await releaseSnapshot(env,now));
 let x;try{const raw=await request.text();if(raw.length<=4000)x=JSON.parse(raw)}catch{}
 try{await decide(env.DB,x,now)}catch(e){return e.message==="Invalid decision"?reply({error:e.message},400):e.message==="Changed meanwhile"?reply({error:e.message},409):reply({error:"Decision not saved"},503)}
 return reply(await releaseSnapshot(env,now));
}
// What Master wrote when refusing a video is known to the creative roles from the next episode on.
export async function ownerNotes(db){
 try{return (await db.prepare("SELECT note FROM studio_releases WHERE note IS NOT NULL ORDER BY decided_at DESC LIMIT 3").all()).results.map(r=>"Master ha rifiutato un video finito e ha scritto: "+r.note)}catch{return []}
}
// --- Sending -------------------------------------------------------------------------------------------------------
async function checkChannels(env,fetcher,now){
 const db=env.DB;let found={},error=null;
 try{found=await channelsOf(env.BUFFER_API_KEY,fetcher)}catch(e){error=word(e?.message,160)}
 await db.batch(CHANNELS.map(s=>{const c=found[s];return db.prepare("INSERT OR REPLACE INTO studio_channels VALUES(?,?,?,?,?,?,?)").bind(s,c?.id??null,c?.organization??null,c?.name??null,c?.ready?1:0,error??(c&&!c.ready?"Da ricollegare su Buffer":null),now)}));
}
// One step at each turn of the clock. What was asked of Buffer is written down before asking: a post is never asked for twice
// unless Master says so, even if an answer gets lost.
export async function releaseTick(env,{now=Date.now(),fetcher=fetch,origin="https://aion-control.mikistassi97.workers.dev"}={}){
 const db=env.DB;
 if(!db)return {did:"nothing"};
 let work,old,channels,last,mode;
 try{
  [work,old,channels,last]=(await db.batch([
   db.prepare(`SELECT r.*,${EPISODE} FROM studio_releases r JOIN studio_episodes e ON e.id=r.episode WHERE r.state IN ('approved','sending') OR (r.state='failed' AND r.stored=1 AND r.decided_at IS NOT NULL AND json_extract(r.posts,'$.youtube.state')='error' AND lower(json_extract(r.posts,'$.youtube.error')) LIKE '%maximum number of posts youtube allows in a day (%')`),
   db.prepare("SELECT episode,version,bytes FROM studio_releases WHERE stored=1 AND (state IN ('published','rejected') AND updated_at<? OR state='loading' AND updated_at<?) LIMIT 1").bind(now-KEEP,now-86400000),
   db.prepare("SELECT * FROM studio_channels"),db.prepare(LAST)])).map(r=>r.results);
 }catch(e){if(missing(e))return {did:"nothing"};throw e}
 // Files no longer needed leave the store; the originals are in the project's files.
 if(old[0]&&env.VIDEO){
  const gone=await db.prepare("UPDATE studio_releases SET stored=0,updated_at=? WHERE episode=? AND version=? AND state IN ('published','rejected','loading') RETURNING episode").bind(now,old[0].episode,old[0].version).first();
  if(gone){await forget(env,old[0]);return {did:"cleaned",episode:gone.episode}}
 }
 if(env.AION_PAUSED==="true"||!env.BUFFER_API_KEY||!env.VIDEO||!env.AION_VIEW_TOKEN)return {did:"nothing"};
 try{mode=(await db.prepare("SELECT mode FROM studio_control WHERE id=1").first())?.mode}catch{} // Never chosen.
 if(mode==="paused")return {did:"nothing"};
 const ready=CHANNELS.every(s=>channels.find(c=>c.service===s)?.ready),checked=channels.length?Math.min(...channels.map(c=>c.checked_at)):0;
 // On each channel the first video in order that is not there yet has the next slot: nobody overtakes it.
 const slots=slotsOf(last),taken=new Set();
 for(const x of work.sort(inOrder)){
  const sent=json(x.posts,{});
  const recovered=x.stored&&x.decided_at!=null&&deferredYouTube(sent);
  if(x.state==="failed"&&!recovered){x.due=false;continue}
  x.posts=JSON.stringify(sent);
  const missing=CHANNELS.filter(s=>needsPost(sent[s]));
  x.open=missing.filter(s=>!taken.has(s)&&slots[s]<=now&&(sent[s]?.retry_at??0)<=now);missing.forEach(s=>taken.add(s));
  // A video that only waits for its slot asks nothing of Buffer.
  x.due=x.next_at<=now&&(x.open.length>0||!missing.length||Object.values(sent).some(p=>["asking","queued"].includes(p.state)));
 }
 const row=work.filter(x=>x.due).sort((a,b)=>a.next_at-b.next_at)[0];
 // Buffer's free plan allows 3,000 requests in 30 days: the channels are read every six hours, every hour while one is missing,
 // and always just before a new video starts.
 if(now-checked>=(ready?6*HOUR:HOUR)||row?.state==="approved"&&ready&&now-checked>=8*MINUTE){await checkChannels(env,fetcher,now);return {did:"channels"}}
 if(!row||!ready)return {did:"nothing"};
 // Whoever takes the turn holds it for four minutes.
 const held=await db.prepare("UPDATE studio_releases SET state='sending',started_at=COALESCE(started_at,?1),next_at=?2,updated_at=?1 WHERE episode=?3 AND version=?4 AND state=?5 AND next_at=?6 RETURNING episode").bind(now,now+4*MINUTE,row.episode,row.version,row.state,row.next_at).first();
 if(!held)return {did:"nothing"};
 const posts=json(row.posts,{}),organization=channels.find(c=>c.organization)?.organization;
 let {asset,asset_ready,tries}=row,state="sending",error=null,next=now+4*MINUTE;
 const save=()=>db.prepare("UPDATE studio_releases SET asset=?,asset_ready=?,tries=?,posts=?,state=?,error=?,next_at=?,updated_at=? WHERE episode=? AND version=?").bind(asset,asset_ready,tries,JSON.stringify(posts),state,error,next,now,row.episode,row.version).run();
 // An answer that never arrived: only Master can say whether the post exists.
 for(const p of Object.values(posts))if(p.state==="asking")Object.assign(p,{state:"unsure",error:"Buffer non ha confermato"});
 if(row.open.includes("youtube")&&posts.youtube?.state==="deferred"){
  try{
   const found=await existingYouTubePost(env.BUFFER_API_KEY,{channel:channels.find(c=>c.service==="youtube").channel,organization,asset,...textsOf(row).youtube,since:Math.max(0,(row.decided_at??posts.youtube.at)-24*HOUR)},fetcher);
   if(found){posts.youtube={...found,at:found.at??now};row.open=row.open.filter(s=>s!=="youtube")}
  }catch{
   // A missing read permission or unavailable queue must not turn a retry into a duplicate.
   posts.youtube.retry_at=now+30*MINUTE;row.open=row.open.filter(s=>s!=="youtube");error="Verifica coda YouTube in attesa";
  }
 }
 if(row.open.length)try{
  // A deferred post may have waited longer than the old upload's lifetime. Refresh the asset once, not every poll.
  if(row.open.includes("youtube")&&posts.youtube?.state==="deferred"&&!posts.youtube.reupload_started){
   asset=null;asset_ready=0;posts.youtube.reupload_started=true;
  }
  if(!asset){const r=await uploadVideo(env.BUFFER_API_KEY,{url:origin+await videoLink(env.AION_VIEW_TOKEN,row,now+2*HOUR),filename:(row.presentation?"aion-presentazione":"aion-episodio-"+row.episode)+".mp4",organization},fetcher);asset=r.id;asset_ready=r.ready?1:0}
  else if(!asset_ready){
   const s=await assetState(env.BUFFER_API_KEY,{id:asset,organization},fetcher);
   if(s==="ready")asset_ready=1;else if(s==="failed"){asset=null;throw Error("Buffer non ha letto il video")}
  }
 }catch(e){
  tries++;error=word(e?.message,200);next=now+Math.min(6*HOUR,30*MINUTE*2**(tries-1));
  if(tries>=5)state="failed";
  await save();return {did:"upload_failed",episode:row.episode,error};
 }
 if(row.open.length&&!asset_ready){await save();return {did:"uploading",episode:row.episode}}
 const texts=textsOf(row);
 for(const service of row.open){
  posts[service]={state:"asking",at:now};await save();
  const r=await createPost(env.BUFFER_API_KEY,{service,channel:channels.find(c=>c.service===service).channel,asset,...texts[service]},fetcher);
  if(r.later){delete posts[service];next=now+r.later}else{
   posts[service]={...r,at:now};
   if(service==="youtube")deferredYouTube(posts,now);
  }
 }
 for(const [service,p] of Object.entries(posts))if(p.state==="queued"&&p.at!==now){
  try{Object.assign(p,await postState(env.BUFFER_API_KEY,p.id,fetcher));if(service==="youtube")deferredYouTube(posts,now)}catch{} // Asked again at the next turn.
  if(p.state==="queued"&&now-p.at>86400000)Object.assign(p,{state:"unsure",error:"Dopo un giorno Buffer non dice ancora se è uscito"});
 }
 const all=CHANNELS.map(s=>posts[s]?.state),open=Object.values(posts).filter(p=>p.state==="queued");
 if(all.every(s=>s==="sent"))state="published";
 else if(all.every(s=>["sent","error","unsure"].includes(s))){state="failed";error="Un canale non ha pubblicato"}
 else if(open.length&&now-Math.min(...open.map(p=>p.at))>30*MINUTE)next=Math.max(next,now+30*MINUTE);
 // Nothing under way: the row is free at once.
 else if(!open.length&&next===now+4*MINUTE)next=now;
 // Buffer deletes a file that no post uses: the other channel, later, gets a new upload.
 if(all.includes("error")&&!all.some(s=>["sent","queued","unsure"].includes(s))){asset=null;asset_ready=0}
 await save();
 return {did:state,episode:row.episode,posts:all};
}

