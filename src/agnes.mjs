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
