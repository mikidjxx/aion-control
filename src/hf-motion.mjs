// Moving scenes on Hugging Face ZeroGPU: Wan 2.2 14B image-to-video (Apache 2.0), in a public Space. The free account behind HF_TOKEN has
// five minutes of graphics card a day and no payment card, so nothing can be billed. The token goes to this one address only.
export const HF_SPACE="https://zerogpu-aoti-wan2-2-fp8da-aoti-faster.hf.space",HF_MODEL="Wan 2.2 14B (Hugging Face ZeroGPU)";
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
// picture: base64 of a drawing. Returns the bytes of an MP4 at 16 frames a second.
export async function moveScene({token,picture,prompt,seconds=2,seed=1,type=null,fetcher=fetch,wait=240000}){
 if(!token)throw failed("hf_no_token");
 const kind=type??(picture.startsWith("UklGR")?"image/webp":picture.startsWith("iVBOR")?"image/png":"image/jpeg"),headers={Authorization:"Bearer "+token},signal=AbortSignal.timeout(wait),say=async(why,r)=>failed(why+"_"+r.status,await r.text().catch(()=>""));
 const form=new FormData();form.append("files",new Blob([bytesOf(picture)],{type:kind}),"scene."+kind.slice(6).replace("jpeg","jpg"));
 const up=await fetcher(HF_SPACE+"/gradio_api/upload",{method:"POST",redirect:"manual",headers,body:form,signal});if(!up.ok)throw await say("hf_upload",up);
 // The Space runs in several copies, and the picture and the turn exist only in the one that received them.
 const copy=copyOf(up),where=copy?"/--replicas/"+copy:"",api=HF_SPACE+where+"/gradio_api/";
 const path=(await up.json())?.[0];if(typeof path!=="string")throw failed("hf_upload_empty");
 const data=[{path,meta:{_type:"gradio.FileData"}},prompt,STEPS,NEGATIVE,Math.max(1,Math.min(5,seconds)),1,1,seed,false];
 const ask=await fetcher(api+"call/generate_video",{method:"POST",redirect:"manual",headers:{...headers,"Content-Type":"application/json"},body:JSON.stringify({data}),signal});if(!ask.ok)throw await say("hf_call",ask);
 const id=(await ask.json())?.event_id;if(!/^[\w-]{8,80}$/.test(id??""))throw failed("hf_no_event");
 const line=await fetcher(api+"call/generate_video/"+id,{redirect:"manual",headers,signal});if(!line.ok)throw await say("hf_line",line);
 const {event,data:said}=await lastEvent(line.body);if(event!=="complete")throw failed("hf_"+event,said+" copies:"+[up,ask,line].map(copyOf).join(","));
 let out;try{out=JSON.parse(said)?.[0]}catch{throw failed("hf_answer",said)}
 const file=out?.video?.path??out?.path;if(typeof file!=="string"||!file.startsWith("/"))throw failed("hf_no_video",said);
 // The turn is already paid with the day's minutes: the film is looked for wherever it may be, always on this Space.
 const at="/gradio_api/file="+file.split("/").map(encodeURIComponent).join("/"),given=String(out?.video?.url??out?.url??""),others=[line,ask].map(copyOf).filter(Boolean).map(c=>HF_SPACE+"/--replicas/"+c+at);
 const doors=[...new Set([HF_SPACE+where+at,...(given.startsWith(HF_SPACE+"/")?[given]:[]),...others,HF_SPACE+at])];let film,tried=[];
 for(let n=0;n<3&&!film;n++)for(const door of doors){
  const r=await fetcher(door,{redirect:"manual",headers,signal});if(r.ok){film=r;break}
  tried.push(r.status+" "+(r.headers.get("x-proxied-replica")??"-"));await r.body?.cancel();
 }
 if(!film)throw failed("hf_file","copy "+copy+", "+given.slice(0,140)+", "+tried.join(";"));
 const bytes=new Uint8Array(await film.arrayBuffer());
 if(bytes.length<5000||bytes.length>30000000||new TextDecoder().decode(bytes.slice(4,8))!=="ftyp")throw failed("hf_not_a_film");
 return bytes;
}
// "Try again in 3:12:07": how long until the day's minutes come back.
export const quotaRest=says=>{
 if(!/quota/i.test(says??""))return 0;
 const t=/(\d{1,2}):(\d\d):(\d\d)/.exec(says);return Math.min(Math.max(t?((+t[1]*60+ +t[2])*60+ +t[3])*1000+60000:3600000,600000),86400000);
};
export const clipKey=(episode,name)=>"clip:"+episode+":"+name;
// Without the key or the store the scenes stay drawings, and the workshop may still move them on its own processor.
export const canMove=env=>!!(env.HF_TOKEN&&env.VIDEO);
