import {retryAfterMs} from "../manager/provider-retry.mjs";
import {autorizzaChiamata,fetchGuardato} from "./audit-guard.mjs";
// Moving scenes on Hugging Face ZeroGPU: Wan 2.2 14B image-to-video (Apache 2.0), in a public Space. The free account behind HF_TOKEN has
// five minutes of graphics card a day and no payment card, so nothing can be billed. The token goes only to the Spaces named here and to
// huggingface.co itself, which says how much of the day is left.
export const HF_SPACE="https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space",HF_MODEL="Wan 2.2 14B (Hugging Face ZeroGPU)";
// Official Lightricks Space, public ZeroGPU; same account quota as Wan.
export const HF_LTX_SPACE="https://lightricks-ltx-2-5.hf.space",HF_LTX_MODEL="LTX-2.5 (Hugging Face ZeroGPU)",HF_LTX_SECONDS=130;
export const HF_LTX_FAST_SPACE="https://lightricks-ltx-video-distilled.hf.space",HF_LTX_FAST_MODEL="LTX Video 0.9.8 Distilled (Hugging Face ZeroGPU)",HF_LTX_FAST_SECONDS=120;
const STEPS=4;
const plain=s=>String(s??"").replace(/hf_\w+/g,"(key)").replace(/\s+/g," ").trim().slice(0,300);
// "c3pbze2a-2xrdb" is copy 2xrdb of that release: the address wants only the last part.
const copyOf=r=>/(?:^|-)([a-z0-9]{3,12})$/.exec(r.headers.get("x-proxied-replica")??"")?.[1];
const failed=(why,says)=>Object.assign(Error(why),{says:plain(says)});
const bytesOf=b64=>Uint8Array.from(atob(b64),c=>c.charCodeAt(0));
const NEGATIVE="blurry, static, still picture, text, subtitles, watermark, deformed, extra limbs, extra fingers, fused fingers, photorealistic, 3d render";
// The last event of the stream says how it went; the ones before only keep the line open.
export async function lastEvent(body){
 const reader=body.pipeThrough(new TextDecoderStream()).getReader();let rest="",event="";
 for(;;){
  const {value,done}=await reader.read();rest+=value??"";
  const rows=rest.split("\n");rest=done?"":rows.pop();
  for(const row of rows){
   if(row.startsWith("event:"))event=row.slice(6).trim();
   else if(row.startsWith("data:")&&(event==="complete"||event==="error")){await reader.cancel().catch(()=>{});return {event,data:row.slice(5).trim()}}
  }
  if(done)return {event:"cut",data:""};
 }
}
// What is left today: seconds of graphics card and, counted apart, number of turns. Each has its own time of return.
export async function readQuota({token,fetcher=fetch}){
 const gate=autorizzaChiamata("hf-zerogpu");if(!gate.ok)throw failed("hf_audit_guard",gate.motivo);
 fetcher=fetchGuardato(fetcher);
 if(!token)throw failed("hf_no_token");
 const r=await fetcher("https://huggingface.co/api/spaces/zero-gpu/quota",{redirect:"manual",headers:{Authorization:"Bearer "+token},signal:AbortSignal.timeout(15000)});if(!r.ok){const e=failed("hf_quota_"+r.status);e.retryAfterMs=retryAfterMs(r);throw e;}
 const x=await r.json(),n=v=>Number.isFinite(v)?v:null,at=v=>{
  // The quota endpoint can express reset times in ISO or Unix seconds/milliseconds.
  const ms=typeof v==="number"?(v<1e12?v*1000:v):typeof v==="string"?Date.parse(v):NaN;
  return Number.isFinite(ms)&&ms>0&&ms<8640000000000000?new Date(ms).toISOString():null;
 };
 return {seconds:{left:n(x?.current),of:n(x?.base),back:at(x?.resetsAt)},turns:{left:n(x?.runs?.remaining),of:n(x?.runs?.limit),back:at(x?.runs?.resetsAt)}};
}
// "You have exceeded your ZeroGPU runs limit" does not say when to come back: the time is added in the words that quotaRest reads.
async function withReturn(says,http,now=Date.now()){
 if(!/runs limit/i.test(says)||/again in/i.test(says))return says;
 try{const left=Math.ceil((Date.parse((await readQuota(http)).turns.back)-now)/1000),two=v=>String(v).padStart(2,"0");return left>0&&left<=86400?"Try again in "+Math.floor(left/3600)+":"+two(Math.floor(left/60)%60)+":"+two(left%60)+". "+says:says}catch{return says}
}
// The short way in ("call") answers a refusal with a bare "null" on these Spaces. The queue that their own page uses gives the reason, such as the day's
// minutes being over, so the same turn is asked there once. A refused turn costs nothing; one that is accepted this time counts as the turn.
async function askQueue({root,call,inputs,headers,fetcher,signal}){
 const get=url=>fetcher(url,{redirect:"manual",headers,signal}),r=await get(root+"/config");if(!r.ok)throw failed("hf_config_"+r.status);
 const list=(await r.json())?.dependencies??[],n=list.findIndex(d=>d.api_name===call);if(n<0)throw failed("hf_no_call");
 const session_hash=crypto.randomUUID().replaceAll("-","").slice(0,12);
 const join=await fetcher(root+"/gradio_api/queue/join",{method:"POST",redirect:"manual",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify({data:inputs,event_data:null,fn_index:list[n].id??n,trigger_id:null,session_hash}),signal});
 if(!join.ok)throw failed("hf_join_"+join.status,await join.text().catch(()=>""));
 const line=await get(root+"/gradio_api/queue/data?session_hash="+session_hash);if(!line.ok)throw failed("hf_line_"+line.status);
 const reader=line.body.pipeThrough(new TextDecoderStream()).getReader();let rest="";
 for(;;){
  const {value,done}=await reader.read();rest+=value??"";const rows=rest.split("\n");rest=done?"":rows.pop();
  for(const row of rows){
   if(!row.startsWith("data:"))continue;
   let m;try{m=JSON.parse(row.slice(5))}catch{continue}
   if(m.msg!=="process_completed"&&m.msg!=="unexpected_error")continue;
   await reader.cancel().catch(()=>{});
   if(m.msg==="process_completed"&&m.success)return JSON.stringify(m.output?.data);
   throw failed("hf_error",await withReturn([m.output?.title,m.output?.error??m.message].filter(Boolean).join(": ")||"no reason given",{token:headers.Authorization.slice(7),fetcher}));
  }
  if(done)throw failed("hf_cut");
 }
}
const kindOf=b64=>b64.startsWith("UklGR")?"image/webp":b64.startsWith("iVBOR")?"image/png":"image/jpeg";
// One turn in a public Space: pictures go up, "data" builds the inputs from where they are, and the bytes of the first result come back.
async function turn({space,call,token,pictures=[],data,fetcher,wait,admit,retryQueue=true,quotaSecondi=90}){
 const gate=autorizzaChiamata("hf-zerogpu",{quantita:quotaSecondi});if(!gate.ok)throw failed("hf_audit_guard",gate.motivo);
 fetcher=fetchGuardato(fetcher);
 if(!token)throw failed("hf_no_token");
 const headers={Authorization:"Bearer "+token},signal=AbortSignal.timeout(wait),say=async(why,r)=>failed(why+"_"+r.status,await r.text().catch(()=>""));
 // The Space runs in several copies, and the pictures and the turn exist only in the one that received them.
 let copy,at=()=>space+(copy?"/--replicas/"+copy:"")+"/gradio_api/";const paths=[];
 for(const picture of pictures){
  const kind=kindOf(picture),form=new FormData();form.append("files",new Blob([bytesOf(picture)],{type:kind}),"scene."+kind.slice(6).replace("jpeg","jpg"));
  const up=await fetcher(at()+"upload",{method:"POST",redirect:"manual",headers,body:form,signal});if(!up.ok)throw await say("hf_upload",up);
  copy??=copyOf(up);const path=(await up.json())?.[0];if(typeof path!=="string")throw failed("hf_upload_empty");
  paths.push({path,meta:{_type:"gradio.FileData"}});
 }
 const inputs=data(paths);
 if(admit&&!(await admit()))throw failed("hf_admission_denied");
 const ask=await fetcher(at()+"call/"+call,{method:"POST",redirect:"manual",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify({data:inputs}),signal});if(!ask.ok)throw await say("hf_call",ask);
 copy??=copyOf(ask);
 const id=(await ask.json())?.event_id;if(!/^[\w-]{8,80}$/.test(id??""))throw failed("hf_no_event");
 const line=await fetcher(at()+"call/"+call+"/"+id,{redirect:"manual",headers,signal});if(!line.ok)throw await say("hf_line",line);
 let {event,data:said}=await lastEvent(line.body);
 if(retryQueue&&event==="error"&&said==="null"){if(admit&&!(await admit()))throw failed("hf_admission_denied");said=await askQueue({root:space+(copy?"/--replicas/"+copy:""),call,inputs,headers,fetcher,signal});event="complete"}
 if(event!=="complete")throw failed("hf_"+event,said+" copies:"+[copy,copyOf(ask),copyOf(line)].join(","));
 let out;try{out=JSON.parse(said)?.[0]}catch{throw failed("hf_answer",said)}
 const file=out?.video?.path??out?.path;if(typeof file!=="string"||!file.startsWith("/"))throw failed("hf_no_file",said);
 // The turn is already paid with the day's minutes: what it made is looked for wherever it may be, always on this Space.
 const door="/gradio_api/file="+file.split("/").map(encodeURIComponent).join("/"),given=String(out?.video?.url??out?.url??"");
 const doors=[...new Set([...(copy?[space+"/--replicas/"+copy+door]:[]),...(given.startsWith(space+"/")?[given]:[]),space+door])],tried=[];
 for(let n=0;n<3;n++)for(const door of doors){
  const r=await fetcher(door,{redirect:"manual",headers,signal});if(r.ok)return new Uint8Array(await r.arrayBuffer());
  tried.push(r.status+" "+(copyOf(r)??"-"));await r.body?.cancel();
 }
 throw failed("hf_file","copy "+copy+", "+tried.join(";"));
}
// picture: base64 of a drawing. Returns the bytes of an MP4 at 16 frames a second.
export async function moveScene({token,picture,prompt,seconds=2,seed=1,fetcher=fetch,wait=240000,admit}){
 const bytes=await turn({space:HF_SPACE,call:"generate_video",token,pictures:[picture],fetcher,wait,admit,data:([p])=>[p,prompt,STEPS,NEGATIVE,Math.max(1,Math.min(5,seconds)),1,1,seed,false]});
 if(bytes.length<5000||bytes.length>30000000||new TextDecoder().decode(bytes.slice(4,8))!=="ftyp")throw failed("hf_not_a_film");
 return bytes;
}
// The official /run handler takes prompt, image, H, W, length, seed, decoder,
 // auto length, randomize, enhancement. Keep portrait and cap the lease; no
 // prompt-enhancer GPU, auto length, paid endpoint or replay of uncertain work.
export async function moveLtxScene({token,picture,prompt,seconds=2,seed=1,fetcher=fetch,wait=240000,admit}){
 if(typeof admit!=="function")throw failed("hf_admission_denied");
 const bytes=await turn({space:HF_LTX_SPACE,call:"run",token,pictures:[picture],fetcher,wait,admit,retryQueue:false,quotaSecondi:HF_LTX_SECONDS,
  data:([p])=>[prompt,p,896,512,Math.max(1,Math.min(3,Number(seconds)||2)),seed,"conv",false,false,false]});
 if(bytes.length<5000||bytes.length>30000000||new TextDecoder().decode(bytes.slice(4,8))!=="ftyp")throw failed("hf_not_a_film");
 return bytes;
}
// Official distilled 13B I2V route, separate model and endpoint, same free
// ZeroGPU account. Its xlarge request is 60s doubled for clips <=7s.
export async function moveLtxFastScene({token,picture,prompt,seconds=2,seed=1,fetcher=fetch,wait=240000,admit}){
 if(typeof admit!=="function")throw failed("hf_admission_denied");
 const bytes=await turn({space:HF_LTX_FAST_SPACE,call:"image_to_video",token,pictures:[picture],fetcher,wait,admit,retryQueue:false,quotaSecondi:HF_LTX_FAST_SECONDS,
  data:([p])=>[prompt,NEGATIVE,p,null,896,512,"image-to-video",Math.max(1,Math.min(4,Number(seconds)||2)),9,seed,false,3,false]});
 if(bytes.length<5000||bytes.length>30000000||new TextDecoder().decode(bytes.slice(4,8))!=="ftyp")throw failed("hf_not_a_film");
 return bytes;
}
// Drawings with the characters' portraits as references: FLUX.2 klein 4B (Apache 2.0) in the Space of its makers. Returns base64.
export const HF_DRAW_SPACE="https://black-forest-labs-flux-2-klein-4b.hf.space",HF_DRAW_MODEL="FLUX.2 klein 4B (Hugging Face ZeroGPU)";
export async function drawScene({token,prompt,refs=[],width=576,height=1024,seed=1,fetcher=fetch,wait=90000,admit}){
 const bytes=await turn({space:HF_DRAW_SPACE,call:"infer",token,pictures:refs,fetcher,wait,admit,quotaSecondi:60,
  data:paths=>[prompt,paths.map(image=>({image,caption:null})),"Distilled (4 steps)",seed,false,width,height,4,1,false]});
 if(bytes.length<5000||bytes.length>8000000)throw failed("hf_not_a_picture");
 let s="";for(let i=0;i<bytes.length;i+=8190)s+=btoa(String.fromCharCode(...bytes.subarray(i,i+8190)));
 if(!/^(?:UklGR|iVBOR|\/9j\/)/.test(s))throw failed("hf_not_a_picture");
 return s;
}
// "Try again in 3:12:07": how long until the day's minutes come back.
export const quotaRest=says=>{
 if(!/quota|runs limit|rate limit/i.test(says??""))return 0;
 const t=/(\d{1,2}):(\d\d):(\d\d)/.exec(says);return Math.min(Math.max(t?((+t[1]*60+ +t[2])*60+ +t[3])*1000+60000:3600000,600000),86400000);
};
export const clipKey=(episode,name)=>"clip:"+episode+":"+name;
// Without the key or the store the scenes stay drawings, and the workshop may still move them on its own processor.
// Hugging Face è un percorso secondario: con AION_HF_MANUAL_ONLY=true nessuna catena automatica lo chiama.
// La combo manuale di finalizzazione lo riaccende a mano per una scena, poi si richiude.
export const canMove=(env,manual=false)=>!!(env.HF_TOKEN&&env.VIDEO&&(manual||env.AION_HF_MANUAL_ONLY!=="true"));

