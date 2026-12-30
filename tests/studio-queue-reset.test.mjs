import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA,studioTick,setStudioControl} from "../src/studio.mjs";
import {resetStudioQueue} from "../src/studio-queue-reset.mjs";
import {productionFocus} from "../src/studio-focus.mjs";
import {clipJobs} from "../src/agnes.mjs";
const now=Date.UTC(2026,11,30,3);
async function setup(){const db=database();await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));return db;}
test("queue reset archives unfinished work once, preserves delivered items, provider cooldown and consumptions",async()=>{
 const db=await setup();
 db.sql.exec("INSERT INTO studio_stories(id,kind,idea,total,stage,made,created_at,updated_at) VALUES(1,'season','old',3,'active',1,1,1),(2,'short','done',1,'active',1,1,1)");
 db.sql.prepare("INSERT INTO studio_episodes(id,stage,body,error,next_at,created_at,updated_at) VALUES(1,'draw',?,'horde_403 TimeoutIP',?,1,1),(2,'ready',?,NULL,0,1,1),(3,'ready',?,NULL,0,1,1)").run(JSON.stringify({storia:1}),now+300000,JSON.stringify({storia:2,montato:{}}),JSON.stringify({montato:{}}));
 db.sql.exec("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(2,'v',2000,'waiting',1)");
 db.sql.exec("INSERT INTO studio_days(day,neurons,pictures) VALUES('2026-12-30',100,2)");
 await clipJobs(db,1);
 db.sql.exec("INSERT INTO studio_clip_jobs(episode,name,data,prompt,seconds,seed,state,next_at,created_at,updated_at) VALUES(1,'s01','','',3,1,'waiting',0,1,1)");
 db.sql.prepare("UPDATE studio_state SET busy_until=?").run(now+1);
 assert.equal((await resetStudioQueue(db,"test",now)).status,"busy");
 db.sql.exec("UPDATE studio_state SET busy_until=0");
 assert.deepEqual(await resetStudioQueue(db,"test",now),{status:"reset",episodes:2,stories:1});
 assert.deepEqual(db.sql.prepare("SELECT stage FROM studio_episodes ORDER BY id").all().map(r=>r.stage),["stopped","ready","stopped"]);
 assert.equal(db.sql.prepare("SELECT state FROM studio_clip_jobs").get().state,"failed");
 assert.equal(db.sql.prepare("SELECT until_at FROM studio_provider_cooldowns WHERE provider='horde'").get().until_at,now+300000);
 assert.equal(db.sql.prepare("SELECT neurons FROM studio_days").get().neurons,100);
 assert.equal(db.sql.prepare("SELECT state FROM studio_releases").get().state,"waiting");
 assert.equal(await productionFocus(db),null);
 db.sql.exec("INSERT INTO studio_episodes(stage,body,created_at,updated_at) VALUES('idea','{}',1,1)");
 assert.equal((await resetStudioQueue(db,"test",now+1)).status,"already_reset");
 assert.equal(db.sql.prepare("SELECT stage FROM studio_episodes ORDER BY id DESC LIMIT 1").get().stage,"idea");
});
test("empty production creates one original short without a manual brief",async()=>{
 const db=await setup();await setStudioControl(db,"production",now);
 const result=await studioTick({DB:db,AION_D1_ROUTING:"yes",AION_STUDIO_AUTONOMOUS:"true"},{now,idle:false,fetcher:()=>{throw Error("unexpected request")}});
 assert.equal(result.did,"season");
 const story=db.sql.prepare("SELECT kind,idea,total FROM studio_stories").get();
 assert.equal(story.kind,"short");assert.equal(story.total,1);assert.match(story.idea,/2.5D/);
 assert.equal((await productionFocus(db)).story,result.story);
});
