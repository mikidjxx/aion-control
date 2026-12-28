import test from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";
import {readFileSync} from "node:fs";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA} from "../src/studio.mjs";
import {RELEASE_SCHEMA} from "../src/studio-release.mjs";
import {queueClip} from "../src/agnes.mjs";
import {lineSnapshot,lineRequest} from "../src/studio-line.mjs";
const now=Date.parse("2026-12-28T10:00:00Z");
const quota=left=>async()=>Response.json({current:120,base:300,resetsAt:"2026-12-28T18:00:00Z",runs:{remaining:left,limit:8,resetsAt:"2026-12-28T18:00:00Z"}});
async function studio(more={}){
 const env={DB:database(),AION_VIEW_TOKEN:"view",...more};
 await env.DB.batch([...STUDIO_SCHEMA,...RELEASE_SCHEMA].map(s=>env.DB.prepare(s)));
 await env.DB.prepare("INSERT INTO studio_episodes(id,stage,title,created_at,updated_at) VALUES(-2,'ready','The Last Escape',1,1)").run();
 return env;
}
test("an empty studio has no invented figures",async()=>{
 const x=await lineSnapshot({DB:database()},{now});
 assert.deepEqual(x.videos,[]);assert.equal(x.made.clips,0);assert.equal(x.made.seconds_a_clip,null);assert.equal(x.services.huggingface.quota.state,"no_key");
});
test("every scene says where it is, and what was made is counted from the registry",async()=>{
 const env=await studio({HF_TOKEN:"hf_one",AGNES_API_KEY:"sk-secret"}),db=env.DB;
 for(const name of ["s01","s02","s03","s04"])await queueClip(db,{episode:-2,name,data:"/9j/"+name,prompt:"run",seconds:3},now);
 await db.prepare("UPDATE studio_clip_jobs SET state='ready',number='agnes 77',asked=?,updated_at=? WHERE name='s01'").bind(now,now+90000).run();
 await db.prepare("UPDATE studio_clip_jobs SET state='ready',number='huggingface' WHERE name='s02'").run();
 await db.prepare("UPDATE studio_clip_jobs SET state='moving' WHERE name='s03'").run();
 const x=await lineSnapshot(env,{now,fetcher:quota(3)});
 assert.equal(x.videos[0].title,"The Last Escape");
 assert.deepEqual(x.videos[0].scenes.map(s=>[s.name,s.state,s.maker]),[["s01","ready","agnes"],["s02","ready","huggingface"],["s03","moving","huggingface"],["s04","waiting",null]]);
 assert.deepEqual([x.waiting,x.made.clips,x.made.rescued,x.made.seconds_a_clip],[1,2,1,90]);
 assert.equal(x.services.huggingface.quota.turns.left,3);
 assert.ok(!/hf_one|sk-secret/.test(JSON.stringify(x)));
 // The counter is not asked again at every reading of the page.
 assert.equal((await lineSnapshot(env,{now:now+60000,fetcher:quota(1)})).services.huggingface.quota.turns.left,3);
 assert.equal((await lineSnapshot(env,{now:now+600001,fetcher:quota(1)})).services.huggingface.quota.turns.left,1);
});
test("the drawings of the queue need the dashboard's key",async()=>{
 const env=await studio();await queueClip(env.DB,{episode:-2,name:"s01",data:"/9j/abc",prompt:"run"},now);
 const ask=(q,key="view")=>lineRequest({env,request:new Request("https://a.test/api/studio/line"+q,{headers:{Authorization:"Bearer "+key}})},{now});
 assert.equal((await ask("","no")).status,401);
 assert.equal(await (await ask("?episode=-2&name=s01")).text(),"/9j/abc");
 assert.equal((await ask("?episode=-2&name=s09")).status,404);assert.equal((await ask("?episode=-2&name=../x")).status,400);
});
test("the page shows each scene with its state, and a dash where nothing was measured",async()=>{
 const env=await studio({HF_TOKEN:"hf_two",AGNES_API_KEY:"k"});await queueClip(env.DB,{episode:-2,name:"s01",data:"/9j/",prompt:"run"},now);
 await env.DB.prepare("UPDATE studio_clip_jobs SET error='agnes_429 <b>1015'").run();
 const line=await lineSnapshot(env,{now,fetcher:quota(0)}),script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").match(/<script>([\s\S]*)<\/script>/)[1];
 const element=()=>({classList:{remove(){},toggle(){},contains:()=>false},querySelector:()=>element(),className:""}),document={getElementById:element,addEventListener(){},querySelectorAll:()=>[],body:element(),hidden:true};
 const context=vm.createContext({document,location:{hash:""},matchMedia:()=>({matches:true}),scrollTo(){},setInterval(){},window:{},console,data:line});vm.runInContext(script,context);
 const run=code=>vm.runInContext("d={asOf:"+now+",runs:[],history:[],payments:[],infrastructure:null};line=data;"+code,context);
 const board=run("workshopPanel()");assert.match(board,/The Last Escape/);assert.match(board,/0 scene animate su 1/);assert.match(board,/In coda/);assert.match(board,/servizio pieno/);assert.match(board,/0 su 8 turni/);assert.ok(!/<b>1015/.test(board));
 assert.match(run("videoSigns()"),/Tempo per scena<\/small><b>—/);assert.match(run("line=undefined;videoSigns()"),/In lettura/);
 for(const code of ["workshopPanel()","videoSigns()","outSigns()","agentSigns()","costSigns()","servicesPanel()"])for(const x of ["data","undefined","null"])assert.ok(!/undefined|NaN|\[object/.test(run("line="+x+";"+code)),code+" "+x);
 assert.equal(run("names.map((_,i)=>crew(i)).filter(x=>x.includes('</svg>')).length"),8);
});
test("an old waiting scene is counted and shown behind many finished ones",async()=>{
 const env=await studio();await queueClip(env.DB,{episode:-9,name:"s01",data:"/9j/",prompt:"run"},now-9e6);
 for(let e=1;e<=8;e++)for(let i=1;i<=30;i++)await queueClip(env.DB,{episode:e,name:"s"+String(i).padStart(2,"0"),data:"/9j/",prompt:"run"},now);
 await env.DB.prepare("UPDATE studio_clip_jobs SET state='ready',number='agnes 1' WHERE episode>0").run();
 const x=await lineSnapshot(env,{now});assert.equal(x.waiting,1);assert.equal(x.made.clips,240);assert.ok(x.videos.some(v=>v.episode===-9));assert.equal(x.videos.length,6);
});
test("Hugging Face is not called available without GPU seconds or while the queue lets it rest",()=>{
 const script=readFileSync(new URL("../public/index.html",import.meta.url),"utf8").match(/<script>([\s\S]*)<\/script>/)[1],element=()=>({classList:{remove(){},toggle(){},contains:()=>false},querySelector:()=>element(),className:""});
 const context=vm.createContext({document:{getElementById:element,addEventListener(){},querySelectorAll:()=>[],body:element(),hidden:true},location:{hash:""},matchMedia:()=>({matches:true}),scrollTo(){},setInterval(){},window:{},console});vm.runInContext(script,context);
 const see=(seconds,rest)=>vm.runInContext("line="+JSON.stringify({services:{huggingface:{key:true,rest,quota:{state:"read",turns:{left:5,of:8,back:null},seconds:{left:seconds,of:300,back:new Date(Date.now()+7200000).toISOString()}}}}})+";JSON.stringify(hfTurns())",context);
 assert.match(see(120,null),/"ok"\]$/);assert.match(see(0,null),/torna[^]*"warn"\]$/);assert.match(see(120,{until:Date.now()+3600000}),/torna[^]*"warn"\]$/);
});
