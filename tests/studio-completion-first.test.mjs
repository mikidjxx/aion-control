import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA,make} from "../src/studio.mjs";
import {productionFocus,studioTurn,creativeRetryAt,spareCreativeDue} from "../src/studio-focus.mjs";
import {modalTick,modalDone,modalUsage,WORST} from "../src/modal-studio.mjs";
import {clipJobs} from "../src/agnes.mjs";
import {configuredProviders,agentReviewProviders} from "../manager/routes.mjs";

const now=Date.UTC(2026,11,28,12);
const setup=async()=>{const db=database();await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));return db};
const episode=(db,id,stage,body={},title="episode")=>db.sql.prepare("INSERT INTO studio_episodes(id,stage,title,body,created_at,updated_at) VALUES(?,?,?,?,?,?)").run(id,stage,title,JSON.stringify(body),now+id,now+id);
test("The Last Escape holds every later project until a complete release is registered",async()=>{
 const db=await setup();
 episode(db,-2,"ready",{presentazione:true,uscita:{}},"The Last Escape");
 episode(db,8,"script");episode(db,9,"render");
 assert.equal((await productionFocus(db)).episode,-2);
 db.sql.exec("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(-2,'v',2000,'loading',1)");
 assert.equal((await productionFocus(db)).episode,-2);
 db.sql.exec("UPDATE studio_releases SET state='waiting' WHERE episode=-2");
 assert.equal((await productionFocus(db)).episode,8);
});
test("an earlier started season keeps focus between episodes, even with other work underway",async()=>{
 const db=await setup();
 db.sql.exec("INSERT INTO studio_stories(id,kind,idea,total,stage,made,created_at,updated_at) VALUES(1,'season','first',3,'active',1,1,1),(2,'short','second',1,'active',1,2,2)");
 episode(db,1,"ready",{storia:1,montato:{seconds:70}});
 episode(db,2,"script",{storia:2});
 assert.equal((await productionFocus(db)).episode,1);
 db.sql.exec("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(1,'v',2000,'waiting',1)");
 const focus=await productionFocus(db);assert.equal(focus.story,1);assert.equal(focus.stage,"between_episodes");
});
test("recover exactly seven existing clips on Modal, never regenerate or mark missing upload as delivered",async()=>{
 const db=await setup();episode(db,-2,"ready",{presentazione:true,uscita:{}},"The Last Escape");episode(db,8,"render");
 const kv=new Map(),orders=[];
 const env={DB:db,VIDEO:{list:async()=>({keys:[...kv.keys()].map(name=>({name})),list_complete:true})},MODAL_TOKEN_SECRET:"test"};
 const tick=t=>modalTick(env,{now:t,fetcher:async(_url,o)=>{orders.push(JSON.parse(JSON.parse(o.body).text));return Response.json({ok:true})}});
 await clipJobs(db,-2);
 assert.equal((await tick(now)).why,"recovery_clips_missing");assert.equal(orders.length,0);
 for(let i=1;i<=7;i++){const name="s"+String(i).padStart(2,"0");db.sql.prepare("INSERT INTO studio_clip_jobs(episode,name,data,prompt,seconds,seed,state,next_at,created_at,updated_at) VALUES(-2,?,'','',3,1,'ready',0,0,0)").run(name);kv.set("clip:-2:"+name,true)}
 assert.equal((await tick(now+600001)).kind,"montage");assert.equal(orders[0].episode,-2);
 assert.equal((await modalUsage(db,now)).spent,WORST);
 await modalDone(env,{run:orders[0].run,seconds:20},now+610000);
 assert.equal((await productionFocus(db)).episode,-2);
 assert.equal(db.sql.prepare("SELECT stage FROM studio_episodes WHERE id=-2").get().stage,"ready","never rewind a presentation into the episode pipeline");
 db.sql.exec("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(-2,'v',2000,'waiting',1)");
 assert.equal((await productionFocus(db)).episode,8);
});
test("a partial three-act script resumes with act two instead of repaying act one",async()=>{
 const input={idea:{titolo:"A",ospite:{nome:"Ospite"}},nomi:["Nina","Lumo"]},rows=Array.from({length:10},(_,i)=>i<8?{chi:"Nina",testo:"This is a full line."}:{chi:"",testo:"",azione:"Nina salta verso la porta",durata:2});
 const visited=[],desk=limit=>({room:()=>true,elapsed:()=>0,ask:async(role,sys,data)=>{if(data.atto){if(data.atto>limit)return null;visited.push(data.atto);return {engine:"writer"+data.atto,value:{titolo:"A",battute:rows,riassunto:"Una scelta cambia tutto."}}}return {engine:"critic",value:{mark:9,defects:[]}}}});
 const first=await make(desk(1),{},"sceneggiatore",input,{rounds:1});
 assert.deepEqual(visited,[1]);assert.equal(first.partial.engines.length,1);assert.equal(first.drafts.length,0);
 const last=await make(desk(3),{},"sceneggiatore",input,{rounds:1,partial:first.partial});
 assert.deepEqual(visited,[1,2,3]);assert.equal(last.drafts[0].value.battute.length,30);
 assert.deepEqual(last.drafts[0].engines,["writer1","writer2","writer3"]);
});
test("the manager and studio share attested legacy cloud aliases without admitting a denied plan",()=>{
 const env={AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_GROQ_FREE_VERIFIED:"true",AION_GROQ_KEY:"test"};
 assert.ok(configuredProviders(env).some(p=>p.id.startsWith("groq:")));
 assert.ok(agentReviewProviders(env,"Crypto Work").some(p=>p.id.startsWith("groq:")));
 for(const change of [{AION_GROQ_ZERO_SPEND:"no"},{GROQ_API_KEY:"different"}]){
  assert.ok(!configuredProviders({...env,...change}).some(p=>p.id.startsWith("groq:")));
  assert.ok(!agentReviewProviders({...env,...change},"Crypto Work").some(p=>p.id.startsWith("groq:")));
 }
});

test("an existing minute is reused for due creative work only, without postponing media or retry backoffs",()=>{
 const due={stage:"script",next_at:now,error:null};
 assert.equal(studioTurn(due,0,now),true);assert.equal(studioTurn(due,2,now),true);
 assert.equal(studioTurn(due,0,now,false),false);
 for(const minute of [1,4])assert.equal(studioTurn(due,minute,now),false);
 assert.equal(studioTurn({...due,next_at:now+1},2,now),false);
 assert.equal(studioTurn({...due,error:"quota"},0,now),true);
 assert.equal(studioTurn({...due,error:"checkpoint"},3,now),true);
 assert.equal(studioTurn({...due,error:"quota",next_at:now+60000},3,now),false);
 assert.equal(studioTurn({...due,busy_until:now+60000},3,now),false);
 assert.equal(studioTurn({...due,busy_until:now+60000},2,now),false);
 assert.equal(creativeRetryAt(now+59999),now+60000);
 assert.equal(creativeRetryAt(now),now+60000);
 assert.equal(studioTurn({...due,error:"quota"},2,now),true);
 for(const stage of ["draw","move"]){assert.equal(studioTurn({...due,stage},0,now),true);assert.equal(studioTurn({...due,stage},2,now),true);assert.equal(studioTurn({...due,stage},4,now),false);assert.equal(studioTurn({...due,stage},0,now,false),false)}
 for(const stage of ["render","ready","stopped"])for(const minute of [0,2])assert.equal(studioTurn({...due,stage},minute,now),false);
});

test("a resting primary episode allows only already-started eligible shorts to wake the scheduler",async()=>{
 const db=await setup();
 db.sql.exec("INSERT INTO studio_stories(id,kind,idea,total,stage,made,created_at,updated_at) VALUES(1,'season','series',3,'active',1,1,1),(2,'short','short one',1,'active',1,2,2),(3,'short','short two',1,'active',1,3,3),(4,'short','third short',1,'active',1,4,4)");
 episode(db,1,"draw",{storia:1});episode(db,2,"script",{storia:2});episode(db,3,"board",{storia:3});episode(db,4,"idea",{storia:4});
 const primary={stage:"draw",episode:1,next_at:now+3600000,busy_until:0};
 assert.equal(await spareCreativeDue(db,primary,now),true);
 assert.equal(await spareCreativeDue(db,{...primary,busy_until:now+1},now),false);
 assert.equal(await spareCreativeDue(db,{...primary,stage:"ready"},now),false);
 db.sql.prepare("UPDATE studio_episodes SET next_at=? WHERE id IN (2,3)").run(now+60000);
 assert.equal(await spareCreativeDue(db,primary,now),false,"third short cannot bypass limit");
 assert.equal(await spareCreativeDue(db,primary,now+60000),true);
});
