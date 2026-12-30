import {selectCircularProvider,completeCircularProvider,nextCircleAt} from "../manager/circular-provider-router.mjs";
import {scoutKey} from "../manager/scout-providers.mjs";
import {talosEyes} from "./studio-media-providers.mjs";
import {cloudProvider,keyless} from "../manager/cloud-providers.mjs";
import {account} from "../manager/accounting.mjs";
import {reserveProvider} from "../manager/provider-quota.mjs";
// Drawings without Workers AI: AI Horde, where volunteers lend their graphics cards. A request joins a queue and is collected at a later turn.
// Its terms claim no rights on the results; anonymous drawings are shared with LAION, so nothing private may be in a prompt.
// Z-Image-Turbo is Apache 2.0: the videos may earn. Most other models of the Horde have licences of their own, so only this one is asked for.
export const HORDE_MODEL="Z-Image-Turbo";
const base="https://aihorde.net/api/v2/generate/",STEPS=9;
// Larger pictures may ask for credits that an anonymous user does not have: then the smaller size is asked for.
export const SIZES=[[768,1344],[576,1024]];
const uuid=/^[0-9a-f-]{36}$/i;
const headers=key=>({apikey:key||"0000000000","Client-Agent":"aion-studio:1:none","Content-Type":"application/json"});
// An address in timeout is left alone for as long as the answer says, or for an hour. What it says is kept without the address.
export function retryDelay(value,now=Date.now()){
 if(!value)return 0;
 const v=value.trim();
 const delay=/^\d+$/.test(v)?Number(v)*1000:Date.parse(v)-now;
 return Number.isFinite(delay)&&delay>0?Math.min(delay,Number.MAX_SAFE_INTEGER-now):0;
}
const refused=async r=>{const x=await r.json().catch(()=>null),t=/(\d+) (?:more )?seconds/.exec(String(x?.message??"")),rc=String(x?.rc??"").slice(0,40);
 return Object.assign(Error("horde_"+r.status),{rc,says:String(x?.message??"").replace(/\d+(?:\.\d+){3}|[0-9a-f]*:[0-9a-f:]+/gi,"(address)").slice(0,240),rest:retryDelay(r.headers.get("Retry-After"),Date.now())||(/^Timeout/.test(rc)?t?Math.min(+t[1]*1000,Number.MAX_SAFE_INTEGER-Date.now()):3600000:0)})};
export async function askHorde(prompt,{key,seed,fetcher=fetch,signal=AbortSignal.timeout(20000)}){
 for(const [i,[width,height]] of SIZES.entries()){
  const r=await fetcher(base+"async",{method:"POST",redirect:"manual",signal,headers:headers(key),body:JSON.stringify({prompt,models:[HORDE_MODEL],nsfw:false,censor_nsfw:true,r2:false,slow_workers:true,
   params:{width,height,steps:STEPS,cfg_scale:1,sampler_name:"k_euler",seed:String(seed),n:1}})});
  if(r.status===202||r.ok){const id=(await r.json())?.id;if(!uuid.test(id??""))throw Error("horde_no_id");return id}
  const e=await refused(r);
  if(e.rc!=="KudosUpfront"||i===SIZES.length-1)throw e;
 }
}
// null: still in the queue. Asking keeps the request alive.
export async function fromHorde(id,{key,fetcher=fetch,signal=AbortSignal.timeout(20000)}){
 const get=async what=>{const r=await fetcher(base+what+"/"+id,{redirect:"manual",signal,headers:headers(key)});if(!r.ok)throw await refused(r);return await r.json()};
 const c=await get("check");
 if(c.faulted||c.is_possible===false)throw Error("horde_faulted");
 if(!c.done)return null;
 const g=(await get("status")).generations?.[0];
 if(!g||g.censored||g.state==="censored")throw Error("horde_censored");
 let img=String(g.img??"");
 if(/^https:\/\/[\w.-]+\.r2\.cloudflarestorage\.com\//.test(img)){
  const r=await fetcher(img,{redirect:"manual",signal});if(!r.ok)throw Error("horde_"+r.status);
  let s="";const b=new Uint8Array(await r.arrayBuffer());for(let i=0;i<b.length;i+=8190)s+=btoa(String.fromCharCode(...b.subarray(i,i+8190)));
  img=s;
 }
 if(img.length<2000||img.length>1400000||!/^[A-Za-z0-9+/]{64}/.test(img))throw Error("horde_empty");
 return img;
}
// Free engines that can look at a picture. One of them must answer, or the drawing waits.
const EYES=[["requesty","AION_REQUESTY_MODEL",/gemma-4/],["kilo","AION_KILO_MODEL",/-vl:free$/]];
// The production registry already knows the free OpenRouter VLM and enforces
// observed account quota; pin it instead of using a text-only/free auto-router.
const OPENROUTER_VISION="nvidia/nemotron-3.5-super-vl:free";
const openrouterKey=env=>env.OPENROUTER_API_KEY||env.AION_OPENROUTER_KEY;
const openrouterVision=env=>env.AION_D1_ROUTING==="yes"&&env.AION_OPENROUTER_ZERO_SPEND==="confirmed"&&!!openrouterKey(env)&&!(env.OPENROUTER_API_KEY&&env.AION_OPENROUTER_KEY&&env.OPENROUTER_API_KEY!==env.AION_OPENROUTER_KEY);
export const nativeVisionConfigured=env=>env.AION_EDGE_ZERO_SPEND==="confirmed"&&typeof env.AI?.run==="function"&&env.AION_EDGE_MODEL==="@cf/google/gemma-4-26b-a4b-it";
export function visionTeam(env){
 return [...EYES.filter(([vendor,setting,sees])=>sees.test(env[setting]??"")&&(env[vendor.toUpperCase()+"_API_KEY"]||keyless.includes(vendor))&&env["AION_"+vendor.toUpperCase()+"_FREE_VERIFIED"]==="true").map(([v])=>v),...(openrouterVision(env)?["openrouter"]:[]),...(scoutKey(env,"talos")?["talos"]:[]),...(nativeVisionConfigured(env)?["cloudflare"]:[])];
}
export async function freeEyes(env,messages,parse,{fetcher=fetch,clock=Date.now,tail=[],record=()=>{},circle={},nativeReview=null,onState=()=>{}}={}){
 const order=visionTeam(env).filter(id=>id!=="cloudflare"||nativeReview);
 if(!order.length)throw Object.assign(Error("no_vision_engine"),{blind:true});
 if(clock()<(circle.nextAt??0))throw Object.assign(Error("vision_circular_wait"),{blind:true});
 // A full failed lap must restart even when the previous tick did not save
 // the reset (no provider was called and therefore no result was recorded).
 if(order.every(id=>(circle.visited??[]).includes(id))){circle.visited=[];onState();}
 let why="vision_quota_or_cooldown";
 const ids=order.map(id=>({id,eligible:!(circle.visited??[]).includes(id)}));
 const save=(id,outcome)=>Object.assign(circle,completeCircularProvider(id,outcome,clock()),{position:order.indexOf(id)+1,total:order.length,visited:outcome==="success"?[]:[...new Set([...(circle.visited??[]),id])]});
 for(let i=0;i<order.length;i++){
  const delay=Math.max(0,(circle.nextAt??0)-clock());if(delay)break;
  const vendor=selectCircularProvider(ids,circle,clock());if(!vendor){circle.nextAt=nextCircleAt(clock());circle.visited=[];onState();break;}ids.find(p=>p.id===vendor).eligible=false;
  let sent=false;
  const dispatch=(...args)=>{sent=true;return fetcher(...args)};
  try{
   let result;
   if(vendor==="cloudflare"){
    const value=await nativeReview(()=>{sent=true});
    if(!value)continue;
    result={value,engine:vendor};
   }else if(vendor==="talos"){
    result=await talosEyes(env,messages,parse,{fetcher:dispatch,clock});
    if(!result)continue;
   }else{
    const setting=EYES.find(([v])=>v===vendor)?.[1];
    const provider=cloudProvider({vendor,model:vendor==="openrouter"?OPENROUTER_VISION:env[setting],key:vendor==="openrouter"?openrouterKey(env):env[vendor.toUpperCase()+"_API_KEY"],freePlanConfirmed:true,publicDataOnly:true,maxRequests:1,fetchImpl:dispatch});
    if(!provider.enabled||!await reserveProvider(env,vendor,clock()))continue;
    result={value:await account(env,vendor,async measure=>parse(await provider.complete({...messages,maxTokens:900,signal:AbortSignal.timeout(40000),measure}))),engine:vendor};
   }
   save(vendor,"success");record(vendor,true);return result;
  }catch(e){
   if(sent){save(vendor,"failure");record(vendor,false);}
   why="Visione "+vendor+" · "+String(e?.message).slice(0,40);
  }
 }
 if(ids.length&&ids.every(p=>!p.eligible)&&clock()>=(circle.nextAt??0)){circle.nextAt=nextCircleAt(clock());circle.visited=[];onState();}
 throw Object.assign(Error(why),{blind:true});
}
