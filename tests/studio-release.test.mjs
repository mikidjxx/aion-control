import test from "node:test";
import assert from "node:assert/strict";
import {createHash,randomBytes} from "node:crypto";
import {readFileSync} from "node:fs";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA} from "../src/studio.mjs";
import {runnerRequest,runnerVideo} from "../src/studio-runner.mjs";
import {GAPS,KEEP,PART_BYTES,ownerNotes,releaseRequest,releaseTexts,releaseTick,serveVideo,youtubeRetryAt} from "../src/studio-release.mjs";
import worker from "../src/worker.mjs";
const start=Date.parse("2026-12-27T10:00:00Z"),MIN=60000,PASS="ab".repeat(32);
const release={titolo:"Il ponte",descrizione:"Un ponte che parla. Immagini e voci create con l'IA.",didascalia:"Kael sfida il ponte. #Kael",hashtag:["#Kael","#AnimazioneIA","#Fantasy","#Uno","#Due","#Tre"]};
async function studio({key=true}={}){
 const files=new Map(),env={DB:database(),AION_VIEW_TOKEN:"view",...(key?{BUFFER_API_KEY:"k"}:{}),VIDEO:{list:async()=>({keys:[...files.keys()].map(name=>({name})),list_complete:true}),get:async k=>files.get(k)??null,put:async(k,v)=>{files.set(k,v)},delete:async k=>{files.delete(k)}}},db=env.DB;
 await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 for(const id of [1,2])await db.prepare("INSERT INTO studio_episodes(id,stage,title,body,created_at,updated_at) VALUES(?,'ready',?,?,?,?)").bind(id,"Ep "+id,JSON.stringify({uscita:release}),start,start).run();
 const auth=now=>db.prepare("INSERT OR REPLACE INTO studio_pass VALUES(?,?)").bind(createHash("sha256").update(PASS).digest("hex"),now+3600000).run();
 const film=async(episode,data,now=start)=>{
  await auth(now);
  const headers={Authorization:"Bearer "+PASS},r=await runnerRequest({env,request:new Request("https://x/api/studio/runner",{method:"POST",headers,body:JSON.stringify({action:"video",episode,bytes:data.length,seconds:69,credits:"Musica: Prova"})})},{now}),job=await r.json();
  if(r.status!==200)return {status:r.status,...job};
  for(let i=0;i<job.parts;i++){const part=data.subarray(i*PART_BYTES,(i+1)*PART_BYTES);job.last=await (await runnerVideo({env,request:new Request(`https://x/api/studio/runner/video?episode=${episode}&version=${job.version}&part=${i}`,{method:"PUT",headers:{...headers,"Content-Length":String(part.length)},body:part})},now)).json()}
  return {status:200,...job};
 };
 const call=async(body,token="view",now=start)=>{const r=await releaseRequest({env,request:new Request("https://x/api/studio/release",{method:body?"POST":"GET",headers:{Authorization:"Bearer "+token},...(body?{body:JSON.stringify(body)}:{})})},now);return {status:r.status,...await r.json()}};
 const item=async(id,now=start)=>(await call(null,"view",now)).items.find(x=>x.episode===id);
 const say=async(action,episode,more={},now=start)=>call({action,episode,version:(await item(episode)).version,...more},"view",now);
 return {env,db,files,film,call,item,say};
}
// Buffer, as its documentation describes it.
function buffer({create=()=>null,services=["youtube","tiktok"],status="sent",queue=()=>[] }={}){
 const seen=[],data=x=>Response.json({data:x});
 const fetcher=async(url,init)=>{
  assert.equal(init.headers.Authorization,"Bearer k");
  const b=JSON.parse(init.body);
  if(url.startsWith("https://uploads.")){seen.push(["upload",b]);return Response.json({id:"asset",status:"ready"})}
  if(b.query.includes("organizations"))return data({account:{organizations:[{id:"org",name:"o"}]}});
  if(b.query.includes("channels("))return data({channels:services.map(s=>({id:"c-"+s,name:s,displayName:"Studio",service:s,isDisconnected:false,isLocked:false}))});
  if(b.query.includes("createPost")){const i=b.variables.input;seen.push(["create",i]);const r=create(i,seen);return r??data({createPost:{__typename:"PostActionSuccess",post:{id:"p-"+i.channelId}}})}
  if(b.query.includes("posts(")){seen.push(["queue",b.variables]);return data({posts:{edges:queue().map(node=>({node})),pageInfo:{hasNextPage:false,endCursor:null}}})}
  if(b.query.includes("post("))return data({post:{id:b.variables.input.id,status,externalLink:"https://example.com/v",error:status==="error"?{message:"No"}:null}});
  throw Error("unexpected "+b.query);
 };
 return {fetcher,seen,posts:()=>seen.filter(x=>x[0]==="create").map(x=>x[1])};
}
const run=async(s,b,from,minutes)=>{for(let m=0;m<=minutes;m+=5)await releaseTick(s.env,{now:from+m*MIN,fetcher:b.fetcher})};
test("the film arrives in parts and is served whole and by ranges only with its signature",async()=>{
 const s=await studio(),data=randomBytes(PART_BYTES*2+777),sent=await s.film(1,data);
 assert.equal(sent.parts,3);assert.equal(sent.last.state,"waiting");
 const {src}=await s.item(1),get=(range,url=src,method="GET")=>serveVideo({env:s.env,request:new Request("https://x"+url,{method,headers:range?{Range:range}:{}})},start);
 const whole=await get();assert.equal(whole.status,200);assert.deepEqual(Buffer.from(await whole.arrayBuffer()),data);
 for(const [range,a,b] of [["bytes=0-1",0,1],[`bytes=${PART_BYTES-3}-${PART_BYTES+3}`,PART_BYTES-3,PART_BYTES+3],["bytes=-5",data.length-5,data.length-1],[`bytes=${PART_BYTES}-`,PART_BYTES,data.length-1]]){
  const r=await get(range);assert.equal(r.status,206);assert.equal(r.headers.get("Content-Range"),`bytes ${a}-${b}/${data.length}`);assert.deepEqual(Buffer.from(await r.arrayBuffer()),data.subarray(a,b+1),range)}
 assert.equal((await get("bytes=999999999-")).status,416);assert.equal((await get(null,src,"HEAD")).headers.get("Content-Length"),String(data.length));
 for(const bad of [src.replace(/s=./,"s=x"),src.replace(/e=\d+/,"e=9999999999999"),src.replace(/&s=.*/,"")])assert.equal((await get(null,bad)).status,404);
 assert.equal((await serveVideo({env:s.env,request:new Request("https://x"+src)},start+13*3600000)).status,404,"the address expires");
});
test("only the dashboard's key decides, and only on the file that was watched",async()=>{
 const s=await studio();await s.film(1,randomBytes(2000));const {version}=await s.item(1);
 assert.equal((await s.call({action:"approve",episode:1,version},PASS)).status,401,"the workshop cannot approve");
 assert.equal((await s.call(null,"no")).status,401);
 await s.film(1,randomBytes(3000));
 assert.equal((await s.call({action:"approve",episode:1,version})).status,409,"another film took its place");
 assert.equal((await s.call({action:"publish",episode:1,version})).status,400);
 assert.equal(s.files.size,1,"the old film left the store");
 assert.equal((await s.say("approve",1)).status,200);assert.equal((await s.film(1,randomBytes(2000))).status,409,"an approved film is not replaced");
 assert.equal((await s.say("withdraw",1)).items.find(x=>x.episode===1).state,"waiting");
});
test("nothing goes out without a yes, without the key or during a pause",async()=>{
 const s=await studio(),b=buffer();await s.film(1,randomBytes(2000));
 await run(s,b,start,60);assert.equal(b.seen.length,0,"waiting for Master");
 await s.say("approve",1);s.env.AION_PAUSED="true";await run(s,b,start+70*MIN,20);assert.equal(b.seen.length,0);
 delete s.env.AION_PAUSED;delete s.env.BUFFER_API_KEY;await run(s,b,start+100*MIN,20);assert.equal(b.seen.length,0);
});
test("an approved film goes once to both channels with the AI label, the next one at each channel's own rhythm",async()=>{
 const s=await studio(),b=buffer();await s.film(1,randomBytes(2000));await s.film(2,randomBytes(2000));await s.say("approve",2);await s.say("approve",1);
 await run(s,b,start,60);
 assert.deepEqual(b.posts().map(p=>p.channelId),["c-youtube","c-tiktok"]);
 const [y,t]=b.posts();
 assert.equal(y.metadata.youtube.isAiGenerated,true);assert.equal(t.metadata.tiktok.isAiGenerated,true);assert.equal(y.metadata.youtube.title,"Il ponte");assert.equal(y.mode,"shareNow");assert.deepEqual(y.assets,[{video:{id:"asset"}}]);
 const link=new URL(b.seen[0][1].url);assert.equal((await serveVideo({env:s.env,request:new Request(link)},start+30*MIN)).status,200,"Buffer can read the film");
 const one=await s.item(1,start+HOUR);assert.equal(one.state,"published");assert.equal(one.posts.tiktok.url,"https://example.com/v");
 const two=await s.item(2,start+HOUR);assert.equal(two.state,"approved");assert.ok(Math.abs(two.plan.tiktok-start-GAPS.tiktok)<10*MIN);assert.ok(Math.abs(two.plan.youtube-start-GAPS.youtube)<10*MIN);
 await run(s,b,start+GAPS.tiktok-HOUR,50);assert.equal(b.posts().length,2);
 await run(s,b,start+GAPS.tiktok,60);assert.deepEqual(b.posts().slice(2).map(p=>p.channelId),["c-tiktok"]);
 const half=await s.item(2,start+8*HOUR);assert.equal(half.state,"sending");assert.equal(half.posts.tiktok.state,"sent");assert.deepEqual(Object.keys(half.plan),["youtube"]);
 const asked=b.seen.length;await run(s,b,start+GAPS.youtube-3*HOUR,170);assert.equal(b.seen.length,asked,"one Short a day on YouTube");
 await run(s,b,start+GAPS.youtube,60);assert.deepEqual(b.posts().slice(3).map(p=>p.channelId),["c-youtube"]);assert.equal((await s.item(2)).state,"published");
 assert.equal(b.seen.filter(x=>x[0]==="upload").length,2,"one upload for each film");
 await run(s,b,start+GAPS.youtube+KEEP+2*HOUR,20);assert.equal(s.files.size,0,"published films leave the store after a week");
});
const HOUR=60*MIN;
test("a lost answer is never sent twice by itself, and only the missing channel is tried again",async()=>{
 let lost=true;const s=await studio(),b=buffer({create:i=>{if(i.channelId==="c-tiktok"&&lost){lost=false;throw Error("network")}}});
 await s.film(1,randomBytes(2000));await s.say("approve",1);await run(s,b,start,300);
 let x=await s.item(1);assert.equal(x.state,"failed");assert.equal(x.posts.youtube.state,"sent");assert.equal(x.posts.tiktok.state,"unsure");assert.equal(b.posts().length,2);
 assert.equal((await s.film(1,randomBytes(3000))).status,409,"a film already out on a channel is not replaced");
 assert.equal((await s.say("retry",1)).status,200);await run(s,b,start+400*MIN,60);
 x=await s.item(1);assert.equal(x.state,"published");assert.deepEqual(b.posts().map(p=>p.channelId),["c-youtube","c-tiktok","c-tiktok"]);
});
test("a refusal of Buffer is shown, a request limit only waits",async()=>{
 let n=0;const s=await studio(),b=buffer({create:i=>i.channelId==="c-youtube"?Response.json({data:{createPost:{__typename:"InvalidInputError",message:"Title too long"}}}):n++?null:new Response("{}",{status:429,headers:{"Retry-After":"600"}})});
 await s.film(1,randomBytes(2000));await s.say("approve",1);await run(s,b,start,90);
 const x=await s.item(1);assert.equal(x.state,"failed");assert.equal(x.posts.youtube.error,"Title too long");assert.equal(x.posts.tiktok.state,"sent");
});
const QUOTA_ZERO="You have already scheduled the maximum number of posts YouTube allows in a day (0). Please consider scheduling this post for another day.";
const refusedQuota=()=>Response.json({data:{createPost:{__typename:"InvalidInputError",message:QUOTA_ZERO}}});
test("YouTube daily quota waits for Pacific midnight plus safety margin, including DST",()=>{
 assert.equal(youtubeRetryAt(QUOTA_ZERO,Date.parse("2026-12-28T20:00:00Z")),Date.parse("2026-12-29T08:10:00Z"));
 assert.equal(youtubeRetryAt(QUOTA_ZERO,Date.parse("2026-07-14T20:00:00Z")),Date.parse("2026-07-15T07:10:00Z"));
 assert.equal(youtubeRetryAt(QUOTA_ZERO.replace("(0)","(1)"),start),start+GAPS.youtube);
 assert.equal(youtubeRetryAt("Title too long",start),null);
});
test("a confirmed YouTube quota refusal is retried after reset, sends TikTok only once and keeps YouTube order",async()=>{
 const s=await studio(),reset=youtubeRetryAt(QUOTA_ZERO,start);let refused=true;
 const b=buffer({create:i=>i.channelId==="c-youtube"&&refused?refusedQuota():null});
 for(const id of [1,2]){await s.film(id,randomBytes(2000));await s.say("approve",id)}
 await run(s,b,start,60);
 let x=await s.item(1);assert.equal(x.state,"sending");assert.equal(x.posts.youtube.state,"deferred");assert.equal(x.posts.youtube.retry_at,reset);
 assert.equal(x.plan.youtube,reset);assert.equal(x.posts.tiktok.state,"sent");
 assert.equal(b.posts().filter(p=>p.channelId==="c-youtube").length,1);
 await run(s,b,reset-90*MIN,85);assert.equal(b.posts().filter(p=>p.channelId==="c-youtube").length,1);
 refused=false;await run(s,b,reset,60);
 x=await s.item(1);assert.equal(x.state,"published");
 assert.deepEqual(b.posts().filter(p=>p.channelId==="c-youtube").map(p=>p.metadata.youtube.title),["Il ponte","Il ponte"]);
 assert.equal(b.posts().filter(p=>p.channelId==="c-tiktok"&&p.assets[0].video.id==="asset").length,2,"each approved TikTok was sent once; one for each episode");
 assert.equal(b.seen.filter(p=>p[0]==="upload").length,3,"the deferred retry refreshes the expired media asset once");
});
test("existing approved Raptor-like quota failures recover without resending the queued or sent channel",async()=>{
 for(const tiktok of ["queued","sent"]){
  const s=await studio(),b=buffer();await s.film(1,randomBytes(2000));await s.say("approve",1);
  const old=JSON.stringify({youtube:{state:"error",error:QUOTA_ZERO,at:start},tiktok:{state:tiktok,id:"p-existing",at:start}});
  await s.db.prepare("UPDATE studio_releases SET state=?,posts=?,asset='old',asset_ready=1,next_at=0 WHERE episode=1").bind(tiktok==="queued"?"sending":"failed",old).run();
  const reset=youtubeRetryAt(QUOTA_ZERO,start);
  assert.equal((await s.item(1)).posts.youtube.state,"deferred");
  await run(s,b,start+5*MIN,20);
  assert.equal(b.posts().length,0,"no create before the daily reset");
  await run(s,b,reset,60);
  assert.deepEqual(b.posts().map(p=>p.channelId),["c-youtube"]);
  assert.equal((await s.item(1)).state,"published");
 }
});
test("both channels must be connected before a film starts",async()=>{
 const s=await studio(),b=buffer({services:["youtube"]});await s.film(1,randomBytes(2000));await s.say("approve",1);await run(s,b,start,120);
 assert.equal(b.seen.length,0);const {channels}=await s.call();assert.deepEqual(channels.map(c=>c.ready),[true,false]);
});
test("a presentation goes first, and a film waiting for YouTube does not hold the next one on TikTok",async()=>{
 const s=await studio(),b=buffer(),{youtube:Y,tiktok:T}=GAPS;
 await s.db.prepare("INSERT INTO studio_episodes(id,stage,title,body,created_at,updated_at) VALUES(-1,'ready','Aion Studio',?,?,?)").bind(JSON.stringify({presentazione:true,uscita:release}),start,start).run();
 for(const id of [1,2,-1]){await s.film(id,randomBytes(2000));await s.say("approve",id)}
 const plan=Object.fromEntries((await s.call()).items.map(x=>[x.episode,[x.plan.tiktok-start,x.plan.youtube-start]]));
 assert.deepEqual(plan,{"-1":[0,0],1:[T,Y],2:[2*T,2*Y]});
 assert.equal((await s.call()).items[0].presentation,true);
 await run(s,b,start,60*60);
 const order=c=>b.posts().filter(p=>p.channelId===c).length;assert.equal(order("c-tiktok"),3);assert.equal(order("c-youtube"),3);
 const at=async id=>{const p=JSON.parse((await s.db.prepare("SELECT posts FROM studio_releases WHERE episode=?").bind(id).first()).posts);return [p.tiktok.at,p.youtube.at]};
 const times=[await at(-1),await at(1),await at(2)];
 for(const [k,gap] of [[0,T],[1,Y]])for(const n of [1,2]){const d=times[n][k]-times[n-1][k];assert.ok(d>=gap&&d<gap+30*MIN,`video ${n}, channel ${k}: ${d/HOUR} h`)}
 assert.equal(b.seen[0][1].metadata.filename,"aion-presentazione.mp4");assert.equal(b.seen.filter(x=>x[0]==="upload").length,3);
 const {studioSnapshot}=await import("../src/studio.mjs");assert.deepEqual((await studioSnapshot(s.db,start)).episodes.map(x=>x.id),[2,1]);
});
test("a channel that refuses can be tried again while the other still waits for its slot",async()=>{
 let no=false;const s=await studio(),b=buffer({create:i=>no&&i.channelId==="c-tiktok"?Response.json({data:{createPost:{__typename:"InvalidInputError",message:"No"}}}):null});
 for(const id of [1,2]){await s.film(id,randomBytes(2000));await s.say("approve",id)}
 await run(s,b,start,60);no=true;await run(s,b,start+GAPS.tiktok,60);
 let x=await s.item(2);assert.equal(x.state,"sending");assert.equal(x.posts.tiktok.state,"error");
 no=false;const {version}=x,retry=now=>s.call({action:"retry",episode:2,version},"view",now),later=start+GAPS.tiktok+2*HOUR;
 await s.db.prepare("UPDATE studio_releases SET next_at=?,updated_at=? WHERE episode=2").bind(later+3*HOUR,later).run();
 assert.equal((await retry(later)).status,409,"not while a turn of the clock is sending this film");
 assert.equal((await retry(later+5*MIN)).status,200);await run(s,b,later+10*MIN,60);
 x=await s.item(2);assert.equal(x.posts.tiktok.state,"sent");assert.equal((await s.call({action:"retry",episode:2,version:x.version})).status,409);
 await run(s,b,start+GAPS.youtube,60);assert.equal((await s.item(2)).state,"published");assert.equal(b.posts().filter(p=>p.channelId==="c-youtube").length,2);
});
test("a refused film keeps Master's words for the creative roles",async()=>{
 const s=await studio();await s.film(1,randomBytes(2000));assert.deepEqual(await ownerNotes(s.db),[]);
 await s.say("reject",1,{note:" Ritmo troppo  lento "});const x=await s.item(1);assert.equal(x.state,"rejected");assert.equal(x.note,"Ritmo troppo lento");
 assert.equal((await ownerNotes(s.db))[0],"Master ha rifiutato un video finito e ha scritto: Ritmo troppo lento");assert.equal((await s.say("withdraw",1)).status,200);assert.deepEqual(await ownerNotes(s.db),[]);
});
test("the texts carry the label, the credits, the number and at most five hashtags",()=>{
 const t=releaseTexts(release,{number:2,season:true,credits:"Musica: ACE Music, https://acemusic.ai"});
 assert.equal(t.youtube.title,"Il ponte | Episodio 2");assert.match(t.youtube.text,/acemusic\.ai/);assert.match(t.tiktok.text,/create con l'IA/);assert.equal(t.tiktok.text.match(/#/g).length,5);
 const long=releaseTexts({titolo:"a<b>"+"x".repeat(200)},{number:12,season:true});assert.ok(long.youtube.title.length<=100);assert.ok(!/[<>]/.test(long.youtube.title));
});
test("the worker opens the store by its own address and refuses strangers without reading the database",async()=>{
 const env={AION_VIEW_TOKEN:"view",AION_CLOUDFLARE_PLAN:"paid",DB:{prepare(){throw Error("read")}},VIDEO:{get:async()=>null}},ctx={waitUntil(){}};
 assert.equal((await worker.fetch(new Request("https://x/api/studio/release"),env,ctx)).status,401);
 assert.equal((await worker.fetch(new Request("https://x/api/studio/video/"+"a".repeat(32)+".mp4?n=5&e=9999999999999&s=1"),env,ctx)).status,404);
});
test("the migration matches the code",async()=>{
 const {RELEASE_SCHEMA}=await import("../src/studio-release.mjs"),flat=s=>s.replace(/\s+/g," ").trim(),file=flat(readFileSync(new URL("../migrations/0036_studio_releases.sql",import.meta.url),"utf8"));
 for(const s of RELEASE_SCHEMA)assert.ok(file.includes(flat(s)));
});
test("the panel shows what waits, asks twice before publishing and never claims a publication that did not happen",async()=>{
 const vm=await import("node:vm"),script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").match(/<script>([\s\S]*)<\/script>/)[1];
 const el=()=>({classList:{remove(){},toggle(){},contains:()=>false},querySelector:()=>el(),className:""}),nodes=new Map();
 const c=vm.createContext({document:{getElementById:id=>nodes.get(id)??nodes.set(id,el()).get(id),addEventListener(){},querySelectorAll:()=>[],body:el(),hidden:true},location:{hash:""},matchMedia:()=>({matches:true}),scrollTo(){},setInterval(){},window:{},console});
 vm.runInContext(script,c);
 const s=await studio();await s.film(1,randomBytes(2000));const {status,...snapshot}=await s.call();c.snapshot=snapshot;
 const run=code=>vm.runInContext(code,c);run("d={focus:null};rel=snapshot");
 const panel=run("releasePanel()");assert.match(panel,/1 in attesa/);assert.match(panel,/Approva e pubblica/);assert.match(panel,/<video controls/);assert.match(panel,/Un episodio finito non ha/);assert.ok(!/undefined|NaN/.test(panel));
 assert.match(run("sure='approve'+rel.items.find(x=>x.episode===1).version;releasePanel()"),/Sì, pubblicalo su YouTube e TikTok/);
 assert.ok(!/Sì, pubblicalo/.test(run("rel.items.find(x=>x.episode===1).version='f'.repeat(32);releasePanel()")),"a new film needs both taps again");
 const sent=[];c.fetch=async(u,i)=>{sent.push(JSON.parse(i.body));return {ok:false,status:409}};c.AbortSignal=AbortSignal;c.setTimeout=()=>0;c.clearTimeout=()=>{};
 run("render=()=>{};releaseData=()=>{};decideRelease('approve',1,'e'.repeat(32))");assert.equal(sent[0].version,"e".repeat(32),"the decision names the film on the screen");
 assert.match(run("channelsPanel()"),/Nessun video è stato pubblicato\. 1 video aspetta/);
 c.URL=URL;const links=run("postLinks('https://tiktok.com/@studio.x/video/7')");assert.match(links,/href="https:\/\/www\.tiktok\.com\/@studio\.x\/video\/7"/);assert.match(links,/@studio\.x"[^>]*>Canale/);
 assert.ok(!/Canale/.test(run("postLinks('https://www.youtube.com/shorts/a')")));
 assert.match(run("rel=null;releasePanel()"),/non disponibile/);
});


test("an already scheduled YouTube short is reconciled without a second upload or post",async()=>{
 const s=await studio(),reset=youtubeRetryAt(QUOTA_ZERO,start);
 const b=buffer({queue:()=>[{id:"existing-youtube",status:"scheduled",assets:[{id:"old"}],dueAt:new Date(reset+3600000).toISOString()}]});
 await s.film(1,randomBytes(2000));await s.say("approve",1);
 const old=JSON.stringify({youtube:{state:"error",error:QUOTA_ZERO,at:start},tiktok:{state:"sent",id:"existing-tiktok",at:start}});
 await s.db.prepare("UPDATE studio_releases SET state='failed',posts=?,asset='old',asset_ready=1,next_at=0 WHERE episode=1").bind(old).run();
 await run(s,b,reset,60);
 assert.equal(JSON.parse((await s.db.prepare("SELECT posts FROM studio_releases WHERE episode=1").first()).posts).youtube.id,"existing-youtube");
 assert.equal(b.posts().length,0);assert.equal(b.seen.filter(p=>p[0]==="upload").length,0);
});
test("an unavailable Buffer queue cannot authorize a duplicate retry",async()=>{
 const s=await studio(),reset=youtubeRetryAt(QUOTA_ZERO,start),b=buffer({queue:()=>{throw Error("unavailable")}});
 await s.film(1,randomBytes(2000));await s.say("approve",1);
 const old=JSON.stringify({youtube:{state:"error",error:QUOTA_ZERO,at:start},tiktok:{state:"sent",id:"existing-tiktok",at:start}});
 await s.db.prepare("UPDATE studio_releases SET state='failed',posts=?,asset='old',asset_ready=1,next_at=0 WHERE episode=1").bind(old).run();
 await run(s,b,reset,20);
 assert.equal((await s.item(1)).posts.youtube.state,"deferred");assert.equal(b.posts().length,0);
});
