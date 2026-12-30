import {readQuota,HF_MODEL,HF_DRAW_MODEL,HF_LTX_MODEL,HF_LTX_FAST_MODEL} from "./hf-motion.mjs";
import {AGNES_MODEL,FREE_READ} from "./agnes.mjs";
import {CLIP_BUDGET,FILM_BUDGET} from "./studio-kv-budget.mjs";
// The video workshop as the control centre shows it: every scene in the queue, the services that move them, and what was really made.
// It only reads. A figure that nobody measured is null, and the page says so.
export const LINE_PATH="/api/studio/line";
const headers={"Cache-Control":"no-store"},reply=(body,status=200)=>Response.json(body,{status,headers});
const missing=e=>/no such (?:table|column)/i.test(String(e?.message));
const rows=async(db,sql,...values)=>{try{return (await db.prepare(sql).bind(...values).all()).results}catch(e){if(missing(e))return [];throw e}};
// Hugging Face's own counter. It is asked at most every ten minutes, two after a failure, however many times the page is read.
let kept=null;
async function quotaOf(env,now,fetcher){
 if(!env.HF_TOKEN)return {state:"no_key"};
 if(kept&&kept.token===env.HF_TOKEN&&now-kept.at<(kept.value.state==="read"?600000:120000)&&now>=kept.at)return kept.value;
 let value;try{value={state:"read",read_at:now,...await readQuota({token:env.HF_TOKEN,fetcher})}}catch(e){value={state:"failed",read_at:now,error:String(e?.message??"").slice(0,60)}}
 kept={token:env.HF_TOKEN,at:now,value};return value;
}
// The first word of "number" says who made a finished clip: "agnes 123" or "huggingface".
const makerOf=x=>x.state==="ready"?/^agnes/.test(x.number??"")?"agnes":["huggingface-ltx","huggingface-ltx-fast"].includes(x.number)?x.number:/^huggingface/.test(x.number??"")?"huggingface":x.number==="pixelster"?"pixelster":null:x.state==="moving"?"huggingface":x.state==="pixelster_moving"?"pixelster":["asking","making"].includes(x.state)?"agnes":null;
export async function lineSnapshot(env,{now=Date.now(),fetcher=fetch}={}){
 const db=env.DB;
 const [jobs,totals,rests,clips,films,media,made,sound,checks,agnesCheck,quota]=await Promise.all([
  rows(db,"SELECT j.episode,j.name,j.state,j.number,j.error,j.tries,j.asked,j.seconds,j.next_at,j.created_at,j.updated_at,e.title FROM studio_clip_jobs j LEFT JOIN studio_episodes e ON e.id=j.episode WHERE j.episode IN (SELECT episode FROM studio_clip_jobs GROUP BY episode ORDER BY SUM(state NOT IN ('ready','failed'))>0 DESC,MAX(updated_at) DESC LIMIT 6) ORDER BY j.episode DESC,j.name"),
  rows(db,"SELECT state,CASE WHEN number LIKE 'agnes%' THEN 'agnes' WHEN number IN ('huggingface-ltx','huggingface-ltx-fast') THEN number WHEN number LIKE 'huggingface%' THEN 'huggingface' WHEN number='pixelster' THEN 'pixelster' END maker,tries>0 again,COUNT(*) n,AVG(CASE WHEN asked>0 THEN updated_at-asked END) ms FROM studio_clip_jobs GROUP BY 1,2,3"),
  rows(db,"SELECT service,until,error FROM studio_service_rests WHERE until>?",now),
  rows(db,"SELECT COALESCE(SUM(bytes),0) n FROM studio_clip_storage WHERE expires_at>?",now),
  rows(db,"SELECT COUNT(*) n,COALESCE(SUM(seconds),0) seconds,COALESCE(SUM(CASE WHEN state='published' THEN 1 END),0) out,COALESCE(SUM(CASE WHEN stored=1 THEN bytes END),0) bytes FROM studio_releases WHERE state<>'loading'"),
  rows(db,"SELECT COALESCE(SUM(name GLOB 's[0-9][0-9]'),0) scenes,COALESCE(SUM(name LIKE 'ref-%'),0) portraits FROM studio_media WHERE part=0"),
  rows(db,"SELECT COUNT(*) n FROM studio_episodes e,json_each(e.body,'$.mosse') m WHERE json_extract(m.value,'$.done')"),
  rows(db,"SELECT COUNT(*) n FROM studio_episodes WHERE json_extract(body,'$.montato') IS NOT NULL"),
  rows(db,"SELECT provider,checked_at,json_extract(result,'$.status') status,json_extract(result,'$.error') error FROM external_compute_checks"),
  rows(db,"SELECT state,updated_at,error FROM studio_media_checks WHERE capability='agnes_video'"),
  quotaOf(env,now,fetcher)]);
 // The boards hold the videos still under way and the latest ones; the totals always count the whole queue.
 const many=test=>totals.filter(test).reduce((n,x)=>n+x.n,0),timed=totals.filter(x=>x.state==="ready"&&x.maker==="agnes"&&x.ms!=null),rest=s=>rests.find(x=>x.service===s)??null;
 const videos=[...new Map(jobs.map(x=>[x.episode,x.title])).entries()].map(([episode,title])=>({episode,title,scenes:jobs.filter(x=>x.episode===episode).map(x=>({name:x.name,state:x.state,maker:makerOf(x),error:x.error,tries:x.tries,seconds:x.seconds,next_at:x.next_at,updated_at:x.updated_at}))}));
 return {available:true,asOf:now,videos,
  services:{huggingface:{key:!!env.HF_TOKEN,model:HF_MODEL,draws:HF_DRAW_MODEL,quota,rest:rest("huggingface"),alternative:{model:HF_LTX_MODEL,enabled:!!env.HF_TOKEN&&env.AION_HF_LTX!=="false",sharedQuota:true,rest:rest("huggingface-ltx"),ready:many(x=>x.state==="ready"&&x.maker==="huggingface-ltx")},fast:{model:HF_LTX_FAST_MODEL,enabled:!!env.HF_TOKEN&&env.AION_HF_LTX!=="false",sharedQuota:true,rest:rest("huggingface-ltx-fast"),ready:many(x=>x.state==="ready"&&x.maker==="huggingface-ltx-fast")}},agnes:{key:!!env.AGNES_API_KEY,model:AGNES_MODEL,free_until:FREE_READ,rest:rest("agnes"),diagnostic:agnesCheck[0]??null,ready:many(x=>x.state==="ready"&&x.maker==="agnes"),making:many(x=>["asking","making"].includes(x.state))},modal:{key:!!(env.MODAL_TOKEN_ID&&env.MODAL_TOKEN_SECRET)},compute:checks},
  waiting:many(x=>x.state==="waiting"),failed:many(x=>x.state==="failed"),
  made:{scenes:media[0]?.scenes??0,portraits:media[0]?.portraits??0,clips:many(x=>x.state==="ready")+(made[0]?.n??0),rescued:many(x=>x.state==="ready"&&(x.again||env.AGNES_API_KEY&&["huggingface","huggingface-ltx","huggingface-ltx-fast"].includes(x.maker))),
   films:films[0]?.n??0,film_seconds:films[0]?.seconds??0,published:films[0]?.out??0,with_sound:sound[0]?.n??0,seconds_a_clip:timed.length?Math.round(timed.reduce((a,x)=>a+x.ms*x.n,0)/many(x=>timed.includes(x))/1000):null},
  store:{clips:clips[0]?.n??0,clip_limit:CLIP_BUDGET,films:films[0]?.bytes??0,film_limit:FILM_BUDGET}};
}
// The drawing that a scene in the queue starts from, base64 as it is kept.
const drawingOf=async(db,episode,name)=>(await rows(db,"SELECT data FROM studio_clip_jobs WHERE episode=? AND name=?",episode,name))[0]?.data??null;
export async function lineRequest({env,request},options={}){
 if(!env.AION_VIEW_TOKEN||request.headers.get("Authorization")!=="Bearer "+env.AION_VIEW_TOKEN)return reply({error:"Unauthorized"},401);
 const q=new URL(request.url).searchParams,name=q.get("name"),episode=Number(q.get("episode"));
 if(!name)return reply(await lineSnapshot(env,options));
 if(!/^s\d\d$/.test(name)||!Number.isInteger(episode))return reply({error:"Invalid request"},400);
 const data=await drawingOf(env.DB,episode,name);
 return data?new Response(data,{headers:{"Content-Type":"text/plain","Cache-Control":"private, max-age=3600"}}):reply({error:"Not found"},404);
}

