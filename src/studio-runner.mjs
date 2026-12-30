import {durationForProfile} from "./studio-adaptive.mjs";
import {productionFocus} from "./studio-focus.mjs";
import {svaraSpeech,svaraError} from "./svara-tts.mjs";
import {readFocus} from "./focus.mjs";
import {seriesOf,motionPrompt} from "./studio-roles.mjs";
import {storyFailed,storyWorked,studioTick,studioSnapshot,readMedia,writeMedia,portrait,portraitsOf,sceneName,scenePrompt,STUDIO_SCHEMA,readStudioControl} from "./studio.mjs";
import {openVideo,receivePart,RELEASE_SCHEMA} from "./studio-release.mjs";
import {readQuota,moveScene,HF_MODEL,drawScene,HF_DRAW_MODEL,clipKey,canMove} from "./hf-motion.mjs";
import {queueClip,clipJobs} from "./agnes.mjs";
import {queueScene,readScene,storeScene,modalDone} from "./modal-studio.mjs";
import {CLIP_BYTES} from "./studio-kv-budget.mjs";
import {TRACK_SCHEMA,nextTrack,trackPart,closeTrack} from "./tracks.mjs";
// The workshop that voices and edits runs outside the Worker. It holds no stored key: whoever may write to the database
// leaves there the SHA-256 of a random pass with its end, a few hours at most, and only that pass opens this door.
export const RUNNER_PATH="/api/studio/runner",PASS_MS=6*3600000;
export async function fromWorkshop(request,db,now=Date.now()){
 const pass=/^Bearer ([0-9a-f]{64})$/.exec(request.headers.get("Authorization")??"")?.[1];
 if(!pass)return false;
 const hash=[...new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(pass)))].map(x=>x.toString(16).padStart(2,"0")).join("");
 try{return !!await db.prepare("SELECT 1 ok FROM studio_pass WHERE hash=? AND until>? AND until<=?").bind(hash,now,now+PASS_MS).first()}catch{return false}
}
const reply=(body,status=200)=>Response.json(body,{status,headers:{"Cache-Control":"no-store"}});
const word=(v,n)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
const num=v=>typeof v==="number"&&Number.isFinite(v)?Math.round(v*100)/100:null;
// The last check of the Controllore, on the finished file. Each line says what is wrong.
export function finalCheck(r, duration={min:61,max:120}){
 const out=[];
 if(!Number.isFinite(r.seconds)||!(r.seconds>=duration.min&&r.seconds<=duration.max))out.push("Durata "+r.seconds+" s: richiesta tra "+duration.min+" e "+duration.max+" secondi");
 if(r.width!==1080||r.height!==1920)out.push("Formato "+r.width+"x"+r.height+" invece di 1080x1920");
 if(!(r.loudness>=-17&&r.loudness<=-12))out.push("Volume "+r.loudness+" LUFS fuori misura");
 if(!Number.isFinite(r.peak)||r.peak>-.5||r.peak< -100)out.push("Picchi audio assenti o fuori misura");
 if(!Number.isFinite(r.black)||r.black<0||r.black>1.5)out.push("Schermo nero: misura assente o fuori limite");
 if(!Number.isFinite(r.silence)||r.silence<0||r.silence>3)out.push("Silenzio: misura assente o fuori limite");
 if(!Number.isFinite(r.megabytes)||r.megabytes<=0)out.push("Dimensione file assente o non valida");
 return out;
}
async function toDraw(db,row){
 const body=JSON.parse(row.body),s=body.storia?await db.prepare("SELECT id,kind,total,plan FROM studio_stories WHERE id=?").bind(body.storia).first():null;
 return {ep:{id:row.id,body},series:seriesOf(s?.plan?{...s,plan:JSON.parse(s.plan)}:null)};
}
const picture=v=>typeof v==="string"&&v.length>2000&&/^[A-Za-z0-9+/=]{1,1400000}$/.test(v);
// The parts of the finished film are too big for JSON: each arrives as it is.
export async function runnerVideo({env,request},now=Date.now()){
 return await fromWorkshop(request,env.DB,now)?receivePart({env,request},now):reply({error:"Unauthorized"},401);
}
// A scene for the 2.5D engine goes in, Modal takes it and leaves the clip.
export async function runnerScene({env,request},now=Date.now()){
 if(!await fromWorkshop(request,env.DB,now))return reply({error:"Unauthorized"},401);
 const url=new URL(request.url),episode=Number(url.searchParams.get("episode")),name=url.searchParams.get("name")??"",clip=url.pathname.endsWith("/clip");
 if(!Number.isInteger(episode)||!url.searchParams.get("episode")||!/^s\d\d$/.test(name)||!env.VIDEO)return reply({error:"Invalid scene"},400);
 if(request.method==="GET"){const data=clip?null:await readScene(env,episode,name);return data?new Response(data,{headers:{"Content-Type":"application/gzip","Cache-Control":"no-store"}}):reply({error:"No scene"},404)}
 if(Number(request.headers.get("content-length"))>CLIP_BYTES)return reply({error:"Too large"},413);
 try{await (clip?storeScene:queueScene)(env,episode,name,await request.arrayBuffer(),now);return reply({ok:true})}catch(e){return reply({error:word(e?.message,60)},409)}
}
export async function runnerRequest({env,request},options={}){
 const db=env.DB,now=options.now??Date.now();let x;
 if(!await fromWorkshop(request,db,now))return reply({error:"Unauthorized"},401);
 try{const raw=await request.text();if(raw.length>1500000)return reply({error:"Too large"},413);x=JSON.parse(raw)}catch{return reply({error:"Invalid request"},400)}
 // The pause chosen in the dashboard stops the workshop too, not only the clocks.
 if(await readFocus(db)==="paused")env={...env,AION_PAUSED:"true"};
 if(x.action==="step")return reply(await studioTick(env,{idle:x.idle===true,startNow:x.start===true,...(options.fetcher?{fetcher:options.fetcher}:{})}));
 await db.batch([...STUDIO_SCHEMA,...TRACK_SCHEMA].map(s=>db.prepare(s)));
 // The workshop can draw too, with the same open model on its own processor: no quota and no bill.
 if(x.action==="drawing"){
  const {mode}=await readStudioControl(db);
  const focus=await productionFocus(db);
  const e=mode==="learning"||mode==="paused"||env.AION_PAUSED==="true"||env.AION_STUDIO==="false"||focus?.stage!=="draw"?null:await db.prepare("SELECT id,title,body FROM studio_episodes WHERE stage='draw' AND id=?").bind(focus.episode).first();
  if(!e)return reply({job:null});
  const {ep,series}=await toDraw(db,e);
  return reply({job:{episode:ep.id,title:e.title,portraits:portraitsOf(series,ep).map(p=>({name:p.name,prompt:portrait(p.look,series.style)})),
   scenes:ep.body.tavole.scene.map((s,i)=>({name:sceneName(i),who:s.chi,prompt:scenePrompt(s,ep.body.idea.ospite,series),line:ep.body.copione.battute[i]?.testo,motion:motionPrompt(s,ep.body.idea.ospite,series)}))}});
 }
 if(x.action==="job"){
  const {mode}=await readStudioControl(db);
  if(mode==="learning"||mode==="paused")return reply({job:null});
  // Modal is started for one episode and must not take another.
  const only=Number.isInteger(x.episode)?x.episode:null;
  const focus=await productionFocus(db);
  let selected=focus?.stage==="render"?focus.episode:null;
  // A signed already-running Modal order may finish even if the queue changed meanwhile.
  if(only!=null&&only!==selected){
   let claim=null;try{claim=await db.prepare("SELECT 1 FROM studio_modal_runs WHERE kind='edit' AND episode=? AND state='running'").bind(only).first()}catch(e){if(!/no such table/i.test(String(e?.message)))throw e}
   selected=claim?only:null;
  }
  const e=selected==null?null:await db.prepare("SELECT id,title,body FROM studio_episodes WHERE stage='render' AND next_at<=? AND id=?").bind(now,selected).first();
  if(!e||env.AION_PAUSED==="true"||env.AION_STUDIO==="false")return reply({job:null});
  const b=JSON.parse(e.body),s=b.storia?await db.prepare("SELECT id,kind,total,plan FROM studio_stories WHERE id=?").bind(b.storia).first():null;
  const series=seriesOf(s?.plan?{...s,plan:JSON.parse(s.plan)}:null);
  const track=await nextTrack(db);
  // Voices speak English since Master's choice of 27 December 2026; "sottotitolo" in a line, if there is one, is what is read on screen.
  return reply({job:{...(track?{track}:{}),episode:e.id,production_profile:b.production_profile??null,duration:durationForProfile(b.production_profile),series:series.title,label:s?.kind==="short"?series.title:series.title+" · "+(s?b.numero:e.id),cast:series.cast,lingua:b.lingua==="it"?"it":"en",title:e.title,idea:b.idea,lines:b.copione.battute,scenes:b.tavole.scene,sound:b.suono,edit:b.montaggio,release:b.uscita}});
 }
 // One scene moved by Hugging Face, with the key that only the Worker holds.
 if(x.action==="move"){
  if(env.AION_PAUSED==="true")return reply({error:"Paused"},409);
  if(!picture(x.data)||!word(x.prompt,900))return reply({error:"Invalid scene"},400);
  const begun=Date.now();
  try{
   const film=await moveScene({token:env.HF_TOKEN,picture:x.data,prompt:word(x.prompt,900),seconds:num(x.seconds)??2,seed:Number.isInteger(x.seed)?x.seed:1,...(options.fetcher?{fetcher:options.fetcher}:{})});
   return new Response(film,{headers:{"Content-Type":"video/mp4","Cache-Control":"no-store","X-Seconds":String(Math.round((Date.now()-begun)/1000)),"X-Model":HF_MODEL}});
  }catch(e){return reply({error:word(e?.message,60),says:e?.says??"",seconds:Math.round((Date.now()-begun)/1000)},502)}
 }
 if(x.action==="hf_quota")try{return reply(await readQuota({token:env.HF_TOKEN,...(options.fetcher?{fetcher:options.fetcher}:{})}))}catch(e){return reply({error:word(e?.message,60)},502)}
 // The same with Agnes AI: the scene is left in a queue that the Worker's clock works through, and the clip is then read with "clip".
 if(x.action==="agnes_queue"){
  if(!Number.isInteger(x.episode)||!/^s\d\d$/.test(x.name??"")||!picture(x.data)||!word(x.prompt,1500))return reply({error:"Invalid scene"},400);
  await queueClip(db,{episode:x.episode,name:x.name,data:x.data,prompt:word(x.prompt,1500),seconds:num(x.seconds)??4,seed:Number.isInteger(x.seed)?x.seed:1},now);return reply({ok:true});
 }
 if(x.action==="agnes_jobs"&&Number.isInteger(x.episode))return reply({jobs:await clipJobs(db,x.episode)});
 // One picture made by Hugging Face, for films that are not an episode; "refs" are earlier pictures whose subjects must stay the same.
 if(x.action==="paint"){
  if(env.AION_PAUSED==="true")return reply({error:"Paused"},409);
  const refs=Array.isArray(x.refs)?x.refs:[];
  if(!word(x.prompt,1500)||refs.length>3||!refs.every(picture))return reply({error:"Invalid picture"},400);
  const begun=Date.now(),took=()=>Math.round((Date.now()-begun)/1000);
  try{return reply({data:await drawScene({token:env.HF_TOKEN,prompt:word(x.prompt,1500),refs,seed:Number.isInteger(x.seed)?x.seed:1,...(options.fetcher?{fetcher:options.fetcher}:{})}),seconds:took(),model:HF_DRAW_MODEL})}
  catch(e){return reply({error:word(e?.message,60),says:e?.says??"",seconds:took()},502)}
 }
 if(x.action==="modal_done")return reply({ok:await modalDone(env,x,now)});
 if(x.action==="video")return openVideo(env,x,now);
 const episode=Number.isInteger(x.episode)?x.episode:-1,row=await db.prepare("SELECT id,stage,body,tries FROM studio_episodes WHERE id=?").bind(episode).first();
 if(!row)return reply({error:"Unknown episode"},404);
 if(x.action==="picture"&&/^s\d\d$/.test(x.name??"")){const data=await readMedia(db,episode,x.name);return data?reply({data}):reply({error:"No picture"},404)}
 if(x.action==="clip"&&/^s\d\d$/.test(x.name??"")){
  const film=await env.VIDEO?.get(clipKey(episode,x.name),"arrayBuffer");
  return film?new Response(film,{headers:{"Content-Type":"video/mp4","Cache-Control":"no-store"}}):reply({error:"No clip"},404);
 }
 if(x.action==="track"&&Number.isInteger(x.track)&&Number.isInteger(x.part)){const data=await trackPart(db,x.track,x.part);return data?reply({data}):reply({error:"No track"},404)}
 if(["portrait","drawn","drawings"].includes(x.action)){
  if(row.stage!=="draw")return reply({error:"Not waiting for drawings"},409);
  const {ep,series}=await toDraw(db,row),who=portraitsOf(series,ep).find(p=>p.name===x.who),scenes=ep.body.tavole.scene.map((_,i)=>sceneName(i));
  if(x.action==="portrait"){const data=who&&await readMedia(db,who.episode,who.media);return data?reply({data}):reply({error:"No portrait"},404)}
  if(x.action==="drawn"){
   const [at,name]=who?[who.episode,who.media]:[episode,x.name];
   if(!who&&!scenes.includes(name)||!picture(x.data))return reply({error:"Invalid picture"},400);
   await db.batch(writeMedia(db,at,name,x.data));return reply({ok:true});
  }
  // The episode goes on only when every scene is here and each one was looked at and accepted.
  const by=word(x.by,60),checks=new Map((Array.isArray(x.checks)?x.checks:[]).map(c=>[c?.name,c]));
  const {results}=await db.prepare("SELECT DISTINCT name FROM studio_media WHERE episode=?").bind(episode).all(),here=new Set(results.map(r=>r.name));
  const wrong=scenes.filter(n=>{const c=checks.get(n);return !(here.has(n)&&Number.isFinite(c?.mark)&&c.mark>=7&&c.mark<=10&&c.text===false&&c.body===false)});
  if(!by||wrong.length)return reply({error:"Not accepted",wrong},400);
  ep.body.disegni=Object.fromEntries(scenes.map(n=>[n,{tries:Number.isInteger(checks.get(n).tries)?checks.get(n).tries:1,mark:checks.get(n).mark,done:true,approved:true}]));
  (ep.body.controlli??={}).draw={voto:Math.min(...scenes.map(n=>checks.get(n).mark)),scritto_da:"FLUX.2 klein 4B",controllato_da:by};
  const next=canMove(env)?"move":"render";
  await db.prepare("UPDATE studio_episodes SET stage=?,body=?,tries=0,next_at=0,error=NULL,updated_at=? WHERE id=? AND stage='draw'").bind(next,JSON.stringify(ep.body),now,episode).run();
  return reply({stage:next});
 }
 // The rest writes: only while this episode waits for its editing.
 if(row.stage!=="render")return reply({error:"Not waiting for editing"},409);
 if(x.action==="svara_voice"){
  const b=JSON.parse(row.body),line=Number.isInteger(x.line)&&x.line>0?b.copione?.battute?.[x.line-1]:null;
  if(!line?.testo)return reply({error:"Invalid line"},400);
  try{const wav=await svaraSpeech(env,line.testo,b.lingua==="it"?"it":"en",{fetcher:options.fetcher,clock:()=>now});return new Response(wav,{headers:{"Content-Type":"audio/wav","Cache-Control":"no-store"}})}catch(e){return reply({error:svaraError(e)},503)}
 }
 if(x.action==="preview"&&Number.isInteger(x.part)&&x.part>=0&&x.part<16&&typeof x.data==="string"&&/^[A-Za-z0-9+/=]{1,900000}$/.test(x.data)){
  await db.batch([...(x.part===0?[db.prepare("DELETE FROM studio_media WHERE episode=? AND name='preview'").bind(episode)]:[]),db.prepare("INSERT OR REPLACE INTO studio_media VALUES(?,?,?,?)").bind(episode,"preview",x.part,x.data)]);
  return reply({ok:true});
 }
 if(x.action==="result"){
  const b=JSON.parse(row.body),r=x.report??{},report=x.error?null:{seconds:num(r.seconds),width:num(r.width),height:num(r.height),loudness:num(r.loudness),peak:num(r.peak),black:num(r.black),silence:num(r.silence),megabytes:num(r.megabytes)};
  const wrong=report?finalCheck(report,durationForProfile(b.production_profile)):[word(x.error,200)||"Montaggio fallito"],tries=row.tries+1;
  if(report)b.montato={...report,difetti:wrong,at:now};
  const stage=!wrong.length?"ready":tries>=4?"stopped":"render";
  await db.batch([db.prepare("UPDATE studio_episodes SET stage=?,body=?,tries=?,next_at=?,error=?,updated_at=? WHERE id=? AND stage='render'").bind(stage,JSON.stringify(b),stage==="ready"?0:tries,now+(wrong.length?1800000:0),wrong[0]??null,now,episode),
   ...(b.storia&&stage==="stopped"?[storyFailed(db,b.storia,wrong[0],now)]:b.storia&&stage==="ready"?[storyWorked(db,b.storia)]:[]),
   // Master's track is used once, when the video that holds it is accepted. A file that cannot be read is put aside.
   ...(Number.isInteger(x.track)&&(x.track_played===false||report&&!wrong.length)?closeTrack(db,x.track,episode,x.track_played!==false):[]),
   // Keep every unfinished or not-yet-delivered episode intact, irrespective of its number.
   db.prepare(RELEASE_SCHEMA[0]),
   db.prepare("DELETE FROM studio_media WHERE episode>0 AND (episode<=?-3 AND name<>'preview' OR episode<=?-10) AND episode IN (SELECT e.id FROM studio_episodes e WHERE e.stage='stopped' OR (e.stage='ready' AND EXISTS(SELECT 1 FROM studio_releases r WHERE r.episode=e.id AND (r.state='published' OR (r.stored=1 AND r.state<>'loading')))))").bind(episode,episode)]);
  return reply({stage,wrong});
 }
 return reply({error:"Invalid request"},400);
}

