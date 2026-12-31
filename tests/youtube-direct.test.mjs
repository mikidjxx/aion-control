import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {youtubeSetup,youtubeMetadata,refreshAccessToken,youtubeQueueStep,encodeSession,_resetTokenCache} from "../src/youtube-direct.mjs";
import {registerImport,enqueuePublish,controlSnapshot,importQueueTick,openImportUpload,receiveImportPart} from "../src/control-panel.mjs";

const YT={YT_CLIENT_ID:"cid",YT_CLIENT_SECRET:"csecret",YT_REFRESH_TOKEN:"rtoken"};
const json=(x,status=200,headers={})=>new Response(JSON.stringify(x),
 {status,headers:{"Content-Type":"application/json",...headers}});

// Google finto: token, avvio sessione resumable, pezzi con Range, conferma con id video.
function googleMock({fail=null}={}){
 const calls={token:0,initiate:0,chunks:[],queries:0,buffer:0};
 let received=0,total=0;
 const fetcher=async(url,init={})=>{
  if(String(url).includes("buffer.com")){calls.buffer++;throw Error("Buffer non deve essere chiamato");}
  if(String(url).includes("oauth2.googleapis.com")){
   calls.token++;
   if(fail==="auth")return json({error:"invalid_grant"},400);
   return json({access_token:"access1",expires_in:3600});
  }
  if(String(url).includes("upload/youtube/v3/videos")){
   calls.initiate++;
   total=Number(init.headers["X-Upload-Content-Length"]);
   if(fail==="quota")return json({error:{code:403,message:"quota",errors:[{reason:"quotaExceeded"}]}},403);
   assert.equal(init.headers.Authorization,"Bearer access1");
   const meta=JSON.parse(init.body);
   assert.equal(meta.status.containsSyntheticMedia,true);
   assert.equal(meta.status.selfDeclaredMadeForKids,false);
   return new Response(null,{status:200,headers:{Location:"https://upload.googleapis.com/session/abc"}});
  }
  if(String(url)==="https://upload.googleapis.com/session/abc"){
   const range=init.headers["Content-Range"];
   if(range.startsWith("bytes */")){
    calls.queries++;
    if(received>=total&&total>0)return json({id:"vid123"});
    return new Response(null,{status:308,headers:received?{Range:"bytes=0-"+(received-1)}:{}});
   }
   const m=/bytes (\d+)-(\d+)\/(\d+)/.exec(range);
   calls.chunks.push(range);received=Number(m[2])+1;total=Number(m[3]);
   if(received>=total)return json({id:"vid123"},201);
   return new Response(null,{status:308,headers:{Range:"bytes=0-"+(received-1)}});
  }
  throw Error("unexpected "+url);
 };
 return {fetcher,calls};
}

test("setup reports missing secrets and never invents a connection",()=>{
 const none=youtubeSetup({});
 assert.equal(none.connected,false);
 assert.deepEqual(none.missing,["YT_CLIENT_ID","YT_CLIENT_SECRET","YT_REFRESH_TOKEN"]);
 assert.ok(none.steps.length>=8);
 assert.equal(youtubeSetup(YT).connected,true);
});

test("metadata carries caption hashtags, shorts tag and AI disclosure",()=>{
 const meta=youtubeMetadata({title:"Caveman vs Gorilla",seconds:22,
  social:{lang:"en",hashtags:["#arena","#gorilla","#aivideo"],
   captions:{youtube:{title:"Caveman vs Gorilla #shorts",text:"Hook\nMade with AI.\n#shorts #arena",
    hashtags:["#shorts","#arena","#gorilla","#aivideo"]}}}},YT);
 assert.match(meta.snippet.title,/#shorts/);
 assert.ok(meta.snippet.tags.includes("arena")&&!meta.snippet.tags.some(t=>t.startsWith("#")));
 assert.match(meta.snippet.description,/Made with AI\./);
 assert.equal(meta.status.privacyStatus,"public");
 assert.equal(meta.status.containsSyntheticMedia,true);
 assert.equal(meta.status.selfDeclaredMadeForKids,false);
 const plain=youtubeMetadata({title:"Gara pazza",seconds:45,note:"episodio 2"},YT);
 assert.match(plain.snippet.title,/#shorts$/);
 assert.match(plain.snippet.description,/episodio 2/);
});

test("oauth refresh caches the access token and maps invalid_grant to auth_expired",async()=>{
 _resetTokenCache();
 const {fetcher,calls}=googleMock();
 assert.equal(await refreshAccessToken(YT,fetcher,1000),"access1");
 assert.equal(await refreshAccessToken(YT,fetcher,2000),"access1");
 assert.equal(calls.token,1);
 _resetTokenCache();
 const bad=googleMock({fail:"auth"});
 await assert.rejects(()=>refreshAccessToken(YT,bad.fetcher,1000),e=>e.kind==="auth_expired");
 _resetTokenCache();
});

test("queue step uploads in chunks, resumes from the session and never duplicates",async()=>{
 _resetTokenCache();
 const total=5*1048576+4000,data=new Uint8Array(total);
 const read=async(offset,length)=>data.slice(offset,offset+length);
 const {fetcher,calls}=googleMock();
 const row={title:"Arena",filename:"arena.mp4",bytes:total,seconds:22,asset:null,post_id:null};
 const first=await youtubeQueueStep(YT,row,read,{fetcher,now:1000});
 assert.equal(first.state,"uploading_youtube");
 assert.ok(first.asset.startsWith("yt1|"+5*1048576+"|"));
 // Secondo giro: la sessione salvata dice quanti byte ha YouTube, si manda solo il resto.
 const second=await youtubeQueueStep(YT,{...row,asset:first.asset},read,{fetcher,now:2000});
 assert.equal(second.state,"sent");
 assert.equal(second.post_id,"vid123");
 assert.equal(second.post_url,"https://www.youtube.com/shorts/vid123");
 assert.equal(calls.initiate,1);
 assert.deepEqual(calls.chunks,["bytes 0-5242879/"+total,"bytes 5242880-"+(total-1)+"/"+total]);
 // Già pubblicato: nessun nuovo upload, stesso link.
 const again=await youtubeQueueStep(YT,{...row,post_id:"vid123"},read,{fetcher,now:3000});
 assert.equal(again.state,"sent");assert.equal(calls.initiate,1);
});

test("quota and expired auth are honest queue states, not fake sends",async()=>{
 _resetTokenCache();
 const row={title:"Arena",filename:"a.mp4",bytes:3000,seconds:20,asset:null,post_id:null};
 const read=async(o,l)=>new Uint8Array(l);
 const quota=await youtubeQueueStep(YT,row,read,{fetcher:googleMock({fail:"quota"}).fetcher,now:1000});
 assert.equal(quota.state,"queued");assert.match(quota.error,/Quota YouTube/);
 _resetTokenCache();
 const auth=await youtubeQueueStep(YT,row,read,{fetcher:googleMock({fail:"auth"}).fetcher,now:1000});
 assert.equal(auth.state,"connect_channel");assert.match(auth.error,/scaduto/);
 const missing=await youtubeQueueStep({},row,read,{fetcher:googleMock().fetcher,now:1000});
 assert.equal(missing.state,"connect_channel");assert.match(missing.error,/YT_CLIENT_ID/);
 _resetTokenCache();
});

test("queue routing: youtube direct first, buffer only as fallback",async()=>{
 _resetTokenCache();
 const db=database(),store=new Map();
 const env={DB:db,AION_VIEW_TOKEN:"segreto",...YT,VIDEO:{
  list:async()=>({keys:[...store.keys()].map(name=>({name})),list_complete:true}),
  put:async(k,v)=>store.set(k,v),get:async k=>store.get(k)??null,delete:async k=>store.delete(k)}};
 const open=await openImportUpload(env,{source:"muse",title:"Arena diretta",filename:"arena.mp4",
  bytes:3000,seconds:22,purpose:"publish",channels:["youtube"]},1000);
 const done=await (await receiveImportPart({env,request:new Request(
  "https://x/api/video-imports/part?id="+open.id+"&version="+open.version+"&part=0",
  {method:"PUT",headers:{Authorization:"Bearer segreto","Content-Length":"3000"},body:new Uint8Array(3000)})},2000)).json();
 assert.equal(done.state,"queued"); // collegato diretto: niente attesa Buffer
 const snap=await controlSnapshot(env,3000);
 assert.equal(snap.youtube.connected,true);
 assert.equal(snap.channels[0].via,"Diretto (API YouTube)");
 assert.match(snap.channels[0].state,/senza Buffer/);
 const {fetcher,calls}=googleMock();
 const tick=await importQueueTick(env,{now:4000,fetcher});
 assert.equal(tick.state,"sent");
 assert.equal(calls.buffer,0);
 const after=await controlSnapshot(env,5000);
 assert.equal(after.queue[0].state,"sent");
 assert.equal(after.queue[0].post_url,"https://www.youtube.com/shorts/vid123");
 // Senza segreti YT e senza Buffer: connect_channel onesto, nessuna finta pubblicazione.
 const db2=database();
 const row=await registerImport(db2,{source:"muse",title:"X",url:"https://example.com/x.mp4",
  purpose:"publish",channels:["youtube"],env:{}},1000);
 assert.equal(row.queue.state,"connect_channel");
 assert.match(row.queue.hint,/YouTube diretto/);
 assert.equal((await enqueuePublish(db2,{import_id:row.id,channels:["youtube"]},{BUFFER_API_KEY:"k"},2000)).state,"queued");
 const snap2=await controlSnapshot({DB:db2,BUFFER_API_KEY:"k"},3000);
 assert.equal(snap2.channels[0].via,"Buffer");
 assert.equal(snap2.youtube.connected,false);
 _resetTokenCache();
});
