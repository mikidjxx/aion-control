import {reserveClipStorage,storeClip,abandonClip,CLIP_BYTES} from "./studio-kv-budget.mjs";
// Moving scenes with Agnes AI: agnes-video-2.5-flash, from a drawing to a clip of 4 to 12 seconds, 720x1280. The model costs $0 a second "for a limited
// time" (page read on 27 December 2026), and the account has no payment method. Only this model is ever asked for: the one without "flash" is paid.
// The offer has no end date, so FREE_READ says until when that reading is trusted: later nothing is asked before somebody reads the price again.
export const AGNES_MODEL="agnes-video-2.5-flash",AGNES_API="https://apihub.agnes-ai.com",FREE_READ=Date.UTC(2027,0,11);
export const FRAME_PATH="/api/studio/frame/";
const FRAME_MS=2*3600000,FRAMES="CREATE TABLE IF NOT EXISTS studio_frames (id TEXT PRIMARY KEY,data TEXT NOT NULL,until INTEGER NOT NULL)";
const failed=(why,says,key)=>Object.assign(Error(why),{says:String(says??"").replaceAll(key||"\0","(key)").replace(/\bsk-\S+/g,"(key)").replace(/\s+/g," ").trim().slice(0,300)});
const bytesOf=b64=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
// Agnes AI reads the drawing from an address: a long random one, open for two hours, that holds only that drawing.
export async function publishFrame(db,data,now=Date.now()){
 const id=[...crypto.getRandomValues(new Uint8Array(16))].map(x=>x.toString(16).padStart(2,"0")).join("");
 await db.prepare(FRAMES).run();
 await db.batch([db.prepare("DELETE FROM studio_frames WHERE until<=?").bind(now),db.prepare("INSERT INTO studio_frames VALUES(?,?,?)").bind(id,data,now+FRAME_MS)]);
 return FRAME_PATH+id+".jpg";
}
export async function serveFrame({env,request},now=Date.now()){
 const none=()=>new Response("Not found",{status:404,headers:{"Cache-Control":"no-store"}}),id=/^([0-9a-f]{32})\.jpg$/.exec(new URL(request.url).pathname.slice(FRAME_PATH.length))?.[1];
 if(!id||!["GET","HEAD"].includes(request.method))return none();
 let row;try{row=await env.DB.prepare("SELECT data FROM studio_frames WHERE id=? AND until>?").bind(id,now).first()}catch{}
 if(!row)return none();
 const picture=bytesOf(row.data);
 return new Response(request.method==="HEAD"?null:picture,{headers:{"Content-Type":"image/jpeg","Content-Length":String(picture.length),"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
}
async function talk(url,key,init,fetcher){
 const r=await fetcher(url,{...init,redirect:"manual",headers:{Authorization:"Bearer "+key,...(init.body?{"Content-Type":"application/json"}:{})},signal:AbortSignal.timeout(60000)}),text=await r.text();
 if(!r.ok)throw failed("agnes_"+r.status,text,key);
 try{return JSON.parse(text)}catch{throw failed("agnes_answer",text,key)}
}
// Leaves one scene to be made and returns its number. The clip has the shape of the drawing: a shape asked for here is refused. "last" is the drawing to end on, if there is one.
export async function askClip({key,first,last,prompt,seconds=4,seed=1,now=Date.now(),fetcher=fetch}){
 if(!key)throw failed("agnes_no_key");
 if(now>=FREE_READ)throw failed("agnes_price_unread","The free price was last read on 27 December 2026");
 const body={model:AGNES_MODEL,prompt,mode:"keyframe",first_frame:first,...(last?{last_frame:last}:{}),seconds:String(Math.max(4,Math.min(12,Math.ceil(seconds)))),size:"720P",seed,n:1};
 const x=await talk(AGNES_API+"/v1/videos",key,{method:"POST",body:JSON.stringify(body)},fetcher),id=x?.video_id??x?.id;
 if(typeof id!=="string"||!/^[\w.:=+/-]{4,400}$/.test(id))throw failed("agnes_no_id",JSON.stringify(x),key);
 return id;
}
// null while it is being made, the bytes of the MP4 when it is ready.
export async function readClip({key,id,fetcher=fetch}){
 if(!key)throw failed("agnes_no_key");
 const x=await talk(AGNES_API+"/agnesapi?video_id="+encodeURIComponent(id)+"&model_name="+AGNES_MODEL,key,{method:"GET"},fetcher);
 if(x.status==="failed")throw failed("agnes_failed",JSON.stringify(x.error??x),key);
 if(x.status!=="completed")return null;
 let url;try{url=new URL(x.url)}catch{}if(url?.protocol!=="https:")throw failed("agnes_no_file",JSON.stringify(x),key);
 // The film may sit on another host: the key does not go there.
 const r=await fetcher(url.href,{signal:AbortSignal.timeout(60000)});if(!r.ok)throw failed("agnes_file_"+r.status);
 const film=new Uint8Array(await r.arrayBuffer());
 if(film.length<5000||film.length>30000000||new TextDecoder().decode(film.slice(4,8))!=="ftyp")throw failed("agnes_not_a_film");
 return film;
}
// Scenes waiting for their clip, one at a time in the service. The free queue is often full: the Worker asks again by itself, day and night, and a full
// queue is nobody's fault, so it does not count as a try.
const JOBS="CREATE TABLE IF NOT EXISTS studio_clip_jobs (episode INTEGER NOT NULL,name TEXT NOT NULL,data TEXT NOT NULL,prompt TEXT NOT NULL,seconds REAL NOT NULL,seed INTEGER NOT NULL,state TEXT NOT NULL,number TEXT,error TEXT,tries INTEGER NOT NULL DEFAULT 0,asked INTEGER NOT NULL DEFAULT 0,next_at INTEGER NOT NULL,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,PRIMARY KEY(episode,name))";
const TRIES=3,WAIT_MS=65000,MAKING_MS=45*60000,clipName=(episode,name)=>"clip:"+episode+":"+name;
export async function queueClip(db,{episode,name,data,prompt,seconds=4,seed=1},now=Date.now()){
 await db.prepare(JOBS).run();
 await db.prepare("INSERT OR REPLACE INTO studio_clip_jobs(episode,name,data,prompt,seconds,seed,state,next_at,created_at,updated_at) VALUES(?,?,?,?,?,?,'waiting',?,?,?)").bind(episode,name,data,prompt,seconds,seed,now,now,now).run();
}
export async function clipJobs(db,episode){
 await db.prepare(JOBS).run();
 return (await db.prepare("SELECT name,state,error,tries,asked,seconds,seed,updated_at FROM studio_clip_jobs WHERE episode=? ORDER BY created_at,name").bind(episode).all()).results;
}
export async function clipTick(env,{now=Date.now(),fetcher=fetch,origin="https://aion-control.mikistassi97.workers.dev"}={}){
 const db=env.DB;if(env.AION_PAUSED==="true"||env.AION_STUDIO==="false"||!env.AGNES_API_KEY||!env.VIDEO)return {did:"nothing"};
 let job;
 try{job=await db.prepare("SELECT * FROM studio_clip_jobs WHERE state IN ('making','waiting') ORDER BY state='waiting',created_at,name LIMIT 1").first()}catch{return {did:"nothing"}}
 if(!job||job.next_at>now)return {did:"nothing"};
 const save=(state,x={})=>db.prepare("UPDATE studio_clip_jobs SET state=?,number=?,error=?,tries=?,asked=?,next_at=?,updated_at=? WHERE episode=? AND name=? AND updated_at=?")
  .bind(state,x.number??null,x.error??null,x.tries??job.tries,x.asked??job.asked,x.next??now+WAIT_MS-10000,now,job.episode,job.name,job.updated_at).run();
 const http={key:env.AGNES_API_KEY,fetcher};
 const trouble=async e=>{
  const error=(e.message+" "+(e.says??"")).trim().slice(0,300);
  // No credit, no right or a price to read again: nothing more is asked for anybody until the scene is queued again.
  if(/^agnes_(40[123]|price_unread)$/.test(e.message)){await db.prepare("UPDATE studio_clip_jobs SET state='failed',error=?,updated_at=? WHERE state='waiting' OR (episode=? AND name=?)").bind(error,now,job.episode,job.name).run();return {did:"stopped",error}}
  if(/^agnes_(429|5\d\d)$/.test(e.message)||e.name==="TimeoutError"){await save(job.state,{number:job.number,error});return {did:"full",error}}
  const tries=job.tries+1;await save(tries>=TRIES?"failed":"waiting",{error,tries,next:now+300000});return {did:"failed",error};
 };
 if(job.state==="waiting"){
  try{
   const first=origin+await publishFrame(db,job.data,now),number=await askClip({...http,first,prompt:job.prompt,seconds:job.seconds,seed:job.seed+job.tries,now});
   await save("making",{number,asked:now});return {did:"asked",name:job.name};
  }catch(e){return trouble(e)}
 }
 const key=clipName(job.episode,job.name);
 try{
  const film=await readClip({...http,id:job.number});
  if(!film){if(now-job.asked>MAKING_MS)throw failed("agnes_too_long");await save("making",{number:job.number});return {did:"making",name:job.name}}
  if(film.byteLength>CLIP_BYTES)throw failed("clip_too_large");
  await abandonClip(env,key).catch(()=>{});
  if(!await reserveClipStorage(env,key,now)){await save("making",{number:job.number,error:"no room for the clip"});return {did:"no_room"}}
  await storeClip(env,key,film);await save("ready",{number:job.number});return {did:"ready",name:job.name};
 }catch(e){return trouble(e)}
}
