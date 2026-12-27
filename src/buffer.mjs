// Buffer publishes on YouTube and TikTok for the studio. Read on 2026-12-27: https://developers.buffer.com/guides/hosting-media.md,
// /types/CreatePostInput.html, /types/YoutubePostMetadataInput.html, /types/TikTokPostMetadataInput.html, /guides/error-handling.md
export const CHANNELS=["youtube","tiktok"];
const API="https://api.buffer.com",UPLOADS="https://uploads.buffer.com/uploads/url";
const word=(v,n=200)=>String(v??"").replace(/\s+/g," ").trim().slice(0,n);
// refused: Buffer answered and did nothing. Without it nobody knows what happened.
const fault=(message,more={})=>Object.assign(Error(word(message)),more);
const post=(key,url,body,fetcher,ms)=>fetcher(url,{method:"POST",headers:{Authorization:"Bearer "+key,"Content-Type":"application/json",...(url===UPLOADS?{Prefer:"wait=40"}:{})},body:JSON.stringify(body),redirect:"error",signal:AbortSignal.timeout(ms)});
async function ask(key,query,variables,fetcher){
 const r=await post(key,API,{query,variables},fetcher,20000);
 if(r.status===429)throw fault("Limite di richieste di Buffer",{refused:true,later:Math.min(86400000,Math.max(300000,1000*(Number(r.headers.get("Retry-After"))||3600)))});
 if(r.status===401||r.status===403)throw fault("Chiave di Buffer non accettata",{refused:true});
 const x=await r.json().catch(()=>null),e=x?.errors?.[0];
 if(e){
  const code=e.extensions?.code;
  if(code==="UNAUTHORIZED"||code==="FORBIDDEN")throw fault("Chiave di Buffer non accettata",{refused:true});
  throw fault(e.message??"Errore di Buffer",{refused:["NOT_FOUND","GRAPHQL_VALIDATION_FAILED","BAD_USER_INPUT"].includes(code)||r.status===400});
 }
 if(!r.ok||!x?.data)throw fault("Buffer ha risposto "+r.status);
 return x.data;
}
export async function channelsOf(key,fetcher=fetch){
 const {account}=await ask(key,"query{account{organizations{id name}}}",{},fetcher),found={};
 for(const o of (account?.organizations??[]).slice(0,3)){
  const {channels}=await ask(key,"query($input:ChannelsInput!){channels(input:$input){id name displayName service isDisconnected isLocked}}",{input:{organizationId:o.id}},fetcher);
  const here={};
  for(const c of channels??[])if(CHANNELS.includes(c.service)&&!(here[c.service]?.ready))here[c.service]={id:c.id,organization:o.id,name:word(c.displayName||c.name,80),ready:!c.isDisconnected&&!c.isLocked};
  // A video is uploaded to one organization, so both channels must belong to the same one.
  if(Object.values(here).filter(c=>c.ready).length>Object.values(found).filter(c=>c.ready).length||!Object.keys(found).length)for(const s of CHANNELS)if(here[s])found[s]=here[s];else delete found[s];
 }
 return found;
}
export async function uploadVideo(key,{url,filename,organization},fetcher=fetch){
 const r=await post(key,UPLOADS,{url,metadata:{filename,organizationId:organization}},fetcher,55000),x=await r.json().catch(()=>null);
 if(![200,201,202].includes(r.status)||!x?.id)throw fault("Caricamento su Buffer non riuscito ("+r.status+")"+(typeof x?.error==="string"?": "+x.error:""));
 return {id:String(x.id),ready:r.status!==202&&(x.status??"ready")==="ready"};
}
export async function assetState(key,{id,organization},fetcher=fetch){
 const x=await ask(key,"query($input:AssetsInput!){assets(input:$input){edges{node{id status}}}}",{input:{organizationId:organization,ids:[id]}},fetcher);
 return x.assets?.edges?.find(e=>e.node?.id===id)?.node.status??"processing";
}
// Both networks get their own "made with AI" label besides the words in the text.
const metadata={
 // 1 is Film & Animation.
 youtube:title=>({youtube:{title,categoryId:"1",type:"short",privacy:"public",madeForKids:false,isAiGenerated:true}}),
 tiktok:()=>({tiktok:{isAiGenerated:true}})};
export async function createPost(key,{service,channel,asset,title,text},fetcher=fetch){
 const input={channelId:channel,text,mode:"shareNow",schedulingType:"automatic",needsApproval:false,aiAssisted:true,assets:[{video:{id:asset}}],metadata:metadata[service](title)};
 try{
  const {createPost:r}=await ask(key,"mutation($input:CreatePostInput!){createPost(input:$input){__typename ... on PostActionSuccess{post{id}} ... on MutationError{message}}}",{input},fetcher);
  if(r?.post?.id)return {state:"queued",id:String(r.post.id)};
  if(r?.message)return {state:"error",error:word(r.message)};
  return {state:"unsure",error:"Risposta di Buffer non chiara"};
 }catch(e){
  if(e.later)return {later:e.later};
  return e.refused?{state:"error",error:word(e.message)}:{state:"unsure",error:"Buffer non ha confermato"};
 }
}
export async function postState(key,id,fetcher=fetch){
 const {post:p}=await ask(key,"query($input:PostInput!){post(input:$input){id status externalLink error{message}}}",{input:{id}},fetcher);
 if(p?.status==="sent")return {state:"sent",url:/^https:\/\//.test(p.externalLink??"")?p.externalLink:null};
 if(p?.status==="error")return {state:"error",error:word(p.error?.message||"Pubblicazione non riuscita")};
 return {state:"queued"};
}
