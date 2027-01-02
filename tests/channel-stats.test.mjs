import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {readFileSync} from "node:fs";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA} from "../src/studio.mjs";
import {RELEASE_SCHEMA} from "../src/studio-release.mjs";
import {READ_EVERY,STATS_SCHEMA,statsRequest,statsSnapshot,statsTick} from "../src/channel-stats.mjs";
import worker from "../src/worker.mjs";
const start=Date.parse("2026-12-27T10:00:00Z"),DAY=86400000,HOUR=3600000;
async function studio({ready=1}={}){
 const env={DB:database(),AION_VIEW_TOKEN:"view",BUFFER_API_KEY:"k"},db=env.DB;
 await db.batch([...STUDIO_SCHEMA,...RELEASE_SCHEMA].map(s=>db.prepare(s)));
 for(const s of ["youtube","tiktok"])await db.prepare("INSERT INTO studio_channels VALUES(?,?,'org',?,?,NULL,?)").bind(s,"c-"+s,"Nome "+s,ready,start).run();
 return {env,db};
}
// Buffer, as its documentation describes it. videos: channel -> nodes.
function buffer(videos={},{denied=false,status=200,pageSize=20}={}){
 const asked=[];
 const fetcher=async(url,init)=>{
  assert.equal(init.headers.Authorization,"Bearer k");
  const b=JSON.parse(init.body),i=b.variables.input;asked.push(b);
  if(status!==200)return new Response("{}",{status,headers:{"Retry-After":"7200"}});
  if(b.query.includes("aggregatedPostMetrics")){assert.ok(Date.parse(i.endDateTime)-Date.parse(i.startDateTime)<31*DAY);return denied?Response.json({errors:[{message:"no",extensions:{code:"FORBIDDEN"}}]}):Response.json({data:{aggregatedPostMetrics:{metrics:[]}}})}
  if(denied)assert.ok(!b.query.includes("metrics"),"figures are not asked without the permission");
  const all=videos[i.filter.channelIds[0]]??[],from=Number(b.variables.after??0),page=all.slice(from,from+pageSize);
  return Response.json({data:{posts:{edges:page.map(node=>({node})),pageInfo:{hasNextPage:from+pageSize<all.length,endCursor:String(from+pageSize)}}}});
 };
 return {fetcher,asked};
}
const video=(id,views,more={})=>({id,text:"Testo "+id,sentAt:"2026-12-27T08:00:00Z",externalLink:"https://example.com/"+id,metricsUpdatedAt:"2026-12-27T09:00:00Z",metrics:[{type:"views",value:views},{type:"reactions",value:3},{type:"averageTimeWatched",value:12.5}],...more});
const both=async(s,b,now)=>[await statsTick(s.env,{now,fetcher:b.fetcher}),await statsTick(s.env,{now,fetcher:b.fetcher})];
const of=(x,service)=>x.channels.find(c=>c.service===service);
test("each channel is read on its own and only when due",async()=>{
 const s=await studio(),b=buffer({"c-youtube":[video("y1",100)],"c-tiktok":[video("t1",7),video("t2",5)]});
 assert.deepEqual((await both(s,b,start)).map(x=>x.service),["tiktok","youtube"]);
 assert.equal((await statsTick(s.env,{now:start+HOUR,fetcher:b.fetcher})).did,"nothing");assert.equal(b.asked.length,4);
 assert.equal((await statsTick(s.env,{now:start+READ_EVERY,fetcher:b.fetcher})).did,"read");
 const x=await statsSnapshot(s.env,start);
 assert.deepEqual(of(x,"youtube").posts.map(p=>p.metrics.views),[100]);assert.deepEqual(of(x,"tiktok").daily,[{day:"2026-12-27",posts:2,views:12}]);
});
test("nothing published is a true zero, figures not arrived yet are not",async()=>{
 const s=await studio();await both(s,buffer(),start);
 assert.deepEqual(of(await statsSnapshot(s.env,start),"youtube").daily,[{day:"2026-12-27",posts:0,views:0}]);
 const b=buffer({"c-youtube":[video("y1",0,{metricsUpdatedAt:null})]});await both(s,b,start+DAY);
 const c=of(await statsSnapshot(s.env,start+DAY),"youtube");
 assert.equal(c.posts[0].metrics,null);assert.equal(c.daily[1].views,null);
});
test("a key without the permission is recognised, and the figures already read stay",async()=>{
 const s=await studio();await both(s,buffer({"c-youtube":[video("y1",40)]}),start);
 const b=buffer({"c-youtube":[video("y1",0,{metrics:undefined,metricsUpdatedAt:undefined}),video("y2",0,{metrics:undefined,metricsUpdatedAt:undefined})]},{denied:true});
 await both(s,b,start+DAY);const c=of(await statsSnapshot(s.env,start+DAY),"youtube");
 assert.equal(c.read_error,"no_permission");assert.equal(c.read_at,start);assert.equal(c.daily.length,1);
 assert.deepEqual(Object.fromEntries(c.posts.map(p=>[p.id,p.metrics?.views??null])),{y1:40,y2:null});
});
test("a refused request waits as long as Buffer asks",async()=>{
 const s=await studio(),b=buffer({},{status:429});assert.equal((await statsTick(s.env,{now:start,fetcher:b.fetcher})).did,"failed");
 const r=await s.db.prepare("SELECT next_at,read_at,error FROM channel_reads").first();assert.equal(r.next_at,start+2*HOUR);assert.equal(r.read_at,null);assert.match(r.error,/Limite/);
});
test("long lists are read to the end and our videos carry the episode's title",async()=>{
 const s=await studio(),many=Array.from({length:45},(_,i)=>video("y"+i,1));
 await s.db.prepare("INSERT INTO studio_episodes(id,stage,title,body,created_at,updated_at) VALUES(4,'ready','Il ponte','{}',1,1)").run();
 await s.db.prepare("INSERT INTO studio_releases(episode,version,bytes,state,posts,updated_at) VALUES(4,'v',1,'published',?,1)").bind(JSON.stringify({youtube:{state:"sent",id:"y44"}})).run();
 await both(s,buffer({"c-youtube":many}),start);const c=of(await statsSnapshot(s.env,start),"youtube");
 assert.equal(c.posts.length,45);assert.equal(c.posts.find(p=>p.id==="y44").title,"Il ponte");
});
test("another account connected to the same network starts from nothing",async()=>{
 const s=await studio();await both(s,buffer({"c-youtube":[video("y1",1000)]}),start);
 await s.db.prepare("UPDATE studio_channels SET channel='c-new' WHERE service='youtube'").run();
 const c=of(await statsSnapshot(s.env,start),"youtube");assert.deepEqual([c.posts,c.daily,c.read_at],[[],[],null]);
 await statsTick(s.env,{now:start+HOUR,fetcher:buffer({"c-new":[video("n1",10)]}).fetcher});
 assert.deepEqual(of(await statsSnapshot(s.env,start+HOUR),"youtube").daily.map(x=>x.views),[10]);
});
test("nothing is asked while paused, without a key or with a channel to reconnect",async()=>{
 const b=buffer();
 for(const more of [{AION_PAUSED:"true"},{BUFFER_API_KEY:undefined}]){const s=await studio();assert.equal((await statsTick({...s.env,...more},{now:start,fetcher:b.fetcher})).did,"nothing")}
 assert.equal((await statsTick((await studio({ready:0})).env,{now:start,fetcher:b.fetcher})).did,"nothing");
 assert.equal((await statsTick({DB:database(),BUFFER_API_KEY:"k"},{now:start,fetcher:b.fetcher})).did,"nothing");assert.equal(b.asked.length,0);
});
test("only the dashboard's key reads the page",async()=>{
 const s=await studio(),call=t=>statsRequest({env:s.env,request:new Request("https://x/api/studio/channels",{headers:{Authorization:"Bearer "+t}})},start);
 assert.equal((await call("no")).status,401);assert.equal((await call("view")).status,200);
 const env={AION_VIEW_TOKEN:"view",AION_CLOUDFLARE_PLAN:"paid",DB:{prepare(){throw Error("read")}}};
 assert.equal((await worker.fetch(new Request("https://x/api/studio/channels"),env,{waitUntil(){}})).status,401);
});
test("the migration matches the code",()=>{
 const flat=s=>s.replace(/\s+/g," ").trim(),file=flat(readFileSync(new URL("../migrations/0037_channel_stats.sql",import.meta.url),"utf8"));
 for(const s of STATS_SCHEMA)assert.ok(file.includes(flat(s)));
});
test("the page keeps the channels apart and never invents a number",async()=>{
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").match(/<script>([\s\S]*)<\/script>/)[1];
 const el=()=>({classList:{add(){},remove(){},toggle(){},contains:()=>false},querySelector:()=>el(),className:""}),nodes=new Map();
 const c=vm.createContext({document:{getElementById:id=>nodes.get(id)??nodes.set(id,el()).get(id),addEventListener(){},querySelectorAll:()=>[],body:el(),hidden:true},location:{hash:""},matchMedia:()=>({matches:true}),scrollTo(){},setInterval(){},window:{},console});
 vm.runInContext(script,c);
 const show=async(s,now)=>{c.next=await statsSnapshot(s.env,now);return vm.runInContext("d={};chan=next;statsPage()",c)};
 const s=await studio();await both(s,buffer(),start);let page=await show(s,start);
 assert.match(page,/Nessun video è ancora uscito su YouTube/);assert.match(page,/Nessun video è ancora uscito su TikTok/);assert.match(page,/Visualizzazioni<\/small><b>—/);assert.ok(!/<svg class="chart"/.test(page));
 const b=buffer({"c-youtube":[video("y1",1200,{text:"<b>x</b>"}),video("y2",0,{metricsUpdatedAt:null})]});await both(s,b,start+DAY);page=await show(s,start+DAY);
 assert.match(page,/28\/12\nVisualizzazioni nuove 1\.?200|28\/12&#10;Visualizzazioni nuove 1\.?200/);assert.equal(page.match(/<svg class="chart"/g).length,2,"combined daily chart + YouTube detail chart; TikTok has none");
 assert.match(page,/in arrivo/);assert.match(page,/12,5 s|12\.5 s/);assert.ok(!page.includes("<b>x</b>"));assert.ok(!/>NaN<|\bundefined\b/.test(page)); // base64 covers may contain NaN substring
 // A day without a reading: the views of two days are not drawn as those of one.
 await both(s,buffer({"c-youtube":[video("y1",1500)]}),start+3*DAY);page=await show(s,start+3*DAY);
 assert.match(page,/300 in più dal 28\/12/);assert.ok(!/Visualizzazioni nuove 300/.test(page));
 assert.match(vm.runInContext("chan=null;statsPage()",c),/non disponibili/);
});
