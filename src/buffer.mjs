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
 if(r.status===401||r.status===403)throw fault("Chiave di Buffer non accettata",{refused:true,denied:true});
 const x=await r.json().catch(()=>null),e=x?.errors?.[0];
 if(e){
  const code=e.extensions?.code;
  if(code==="UNAUTHORIZED"||code==="FORBIDDEN")throw fault("Chiave di Buffer non accettata",{refused:true,denied:true});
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
// Before re-submitting a refused Short, reconcile with Buffer's own queue (including native ingestions).
// Exact asset or exact title + description is required; incomplete pagination never authorizes a duplicate.
export async function existingYouTubePost(key,{channel,organization,asset,title,text,since},fetcher=fetch){
 let after=null;const matches=[],trim=x=>String(x??"").replace(/\s+/g," ").trim();
 for(let n=0;n<3;n++){
  const {posts}=await ask(key,"query($first:Int,$after:String,$input:PostsInput!){posts(first:$first,after:$after,input:$input){edges{node{id text status dueAt sentAt externalLink assets{id} metadata{... on YoutubePostMetadata{title type}}}} pageInfo{hasNextPage endCursor}}}",{first:100,after,input:{organizationId:organization,filter:{status:["scheduled","sending","sent"],channelIds:[channel],startDate:new Date(since).toISOString()}}},fetcher);
  if(!Array.isArray(posts?.edges)||typeof posts.pageInfo?.hasNextPage!=="boolean")throw fault("Buffer non ha confermato la coda");
  for(const {node:p} of posts.edges){
   if(!p?.id||!["scheduled","sending","sent"].includes(p.status))continue;
   if((asset&&p.assets?.some(a=>a.id===asset))||(p.metadata?.type==="short"&&trim(title)&&trim(title)===trim(p.metadata.title)&&trim(text)===trim(p.text)))matches.push(p);
  }
  if(!posts.pageInfo.hasNextPage){
   if(matches.length>1)return {state:"unsure",error:"Più Short corrispondenti già presenti su Buffer: verificare prima di inviare"};
   const p=matches[0];if(!p)return null;
   return p.status==="sent"?{state:"sent",id:String(p.id),url:/^https:\/\//.test(p.externalLink??"")?p.externalLink:null,at:time(p.sentAt)}:{state:"queued",id:String(p.id),at:time(p.dueAt)};
  }
  after=posts.pageInfo.endCursor;if(!after)break;
 }
 throw fault("Coda di Buffer non completamente verificata");
}
export async function postState(key,id,fetcher=fetch){
 const {post:p}=await ask(key,"query($input:PostInput!){post(input:$input){id status externalLink error{message}}}",{input:{id}},fetcher);
 if(p?.status==="sent")return {state:"sent",url:/^https:\/\//.test(p.externalLink??"")?p.externalLink:null};
 if(p?.status==="error")return {state:"error",error:word(p.error?.message||"Pubblicazione non riuscita")};
 return {state:"queued"};
}
// --- Figures ---  https://developers.buffer.com/guides/post-metrics.md (read on 2026-12-27; Buffer calls these queries experimental)
// Asked before the videos, so that a key without the insightsRead permission is recognised even while nothing is published.
export async function insightsAllowed(key,{channel,organization},now=Date.now(),fetcher=fetch){
 const iso=t=>new Date(t).toISOString();
 try{
  // The free plan reads back 31 days at most.
  await ask(key,"query($input:AggregatedPostMetricsInput!){aggregatedPostMetrics(input:$input){metrics{type value}}}",{input:{organizationId:organization,channelIds:[channel],startDateTime:iso(now-30*86400000),endDateTime:iso(now)}},fetcher);
 }catch(e){if(e.denied)return false;throw e}
 return true;
}
const time=v=>{const t=Date.parse(v??"");return Number.isFinite(t)?t:null};
// Up to 200 videos for each channel: at one every three days, more than a year.
export async function sentPosts(key,{channel,organization,insights=true},fetcher=fetch){
 const out=[];let after=null;
 for(let page=0;page<10;page++){
  const {posts}=await ask(key,"query($first:Int,$after:String,$input:PostsInput!){posts(first:$first,after:$after,input:$input){edges{node{id text sentAt externalLink"+(insights?" metrics{type value} metricsUpdatedAt":"")+"}} pageInfo{hasNextPage endCursor}}}",
   {first:20,after,input:{organizationId:organization,filter:{status:["sent"],channelIds:[channel]}}},fetcher);
  for(const {node:n} of posts?.edges??[])out.push({id:String(n.id),text:word(n.text,120),url:/^https:\/\//.test(n.externalLink??"")?n.externalLink:null,sent_at:time(n.sentAt),
   // Before the first daily refresh there are no figures yet, and a zero would not be true.
   metrics_at:time(n.metricsUpdatedAt),metrics:Object.fromEntries((n.metricsUpdatedAt&&n.metrics||[]).filter(m=>Number.isFinite(m.value)).map(m=>[m.type,m.value]))});
  after=posts?.pageInfo?.endCursor;
  if(!posts?.pageInfo?.hasNextPage||!after)break;
 }
 return out;
}

