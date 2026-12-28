import test from "node:test";
import assert from "node:assert/strict";
import {createHash,createHmac} from "node:crypto";
import {readFileSync} from "node:fs";
import {database} from "./helpers/d1.mjs";
import {STUDIO_SCHEMA} from "../src/studio.mjs";
import {runnerRequest,runnerScene} from "../src/studio-runner.mjs";
import {modalTick,modalUsage,queueScene,MACHINE,RATE,WORST,MONTH_CAP} from "../src/modal-studio.mjs";
const t0=Date.UTC(2026,11,28,12),film=new Uint8Array(2000);film.set([0,0,0,24,102,116,121,112]);
async function studio(){
 const db=database(),kv=new Map(),orders=[];await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 const env={DB:db,MODAL_TOKEN_SECRET:"as-test",VIDEO:{get:async k=>kv.get(k)??null,put:async(k,v)=>{kv.set(k,v)},delete:async k=>{kv.delete(k)},list:async()=>({keys:[...kv.keys()].map(name=>({name})),list_complete:true})}};
 let answer=()=>Response.json({ok:true});
 const fetcher=async(url,o)=>{const {text,signature}=JSON.parse(o.body);orders.push({...JSON.parse(text),text,signature});return answer()};
 const episode=()=>{const body={idea:{ospite:{voce:"f"}},copione:{battute:[{chi:"Ospite",testo:"hello"}]},tavole:{scene:[{}]},suono:{righe:[{}],musica:{}},montaggio:{scene:[{}]},uscita:{}};
  const id=Number(db.sql.prepare("INSERT INTO studio_episodes(stage,title,body,created_at,updated_at) VALUES('render','T',?,?,?)").run(JSON.stringify(body),t0,t0).lastInsertRowid);
  db.sql.prepare("INSERT INTO studio_media VALUES(?, 's01', 0, 'AAAA')").run(id);return id;
 };
 return {db,env,kv,orders,episode,set:f=>{answer=f},tick:now=>modalTick(env,{now,fetcher})};
}
const call=(s,pass,path,o={},now=t0+60000)=>runnerScene({env:s.env,request:new Request("https://x/api/studio/runner"+path,{...o,headers:{Authorization:"Bearer "+pass}})},now);
const done=(s,pass,x,now=t0+60000)=>runnerRequest({env:s.env,request:new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+pass},body:JSON.stringify({action:"modal_done",...x})})},{now}).then(r=>r.json());
test("a scene goes to Modal with a signed order, comes back as a clip, and its real time is counted",async()=>{
 const s=await studio();await queueScene(s.env,3,"s01",new Uint8Array(500),t0);
 assert.equal((await s.tick(t0)).did,"started");
 const o=s.orders[0],key=createHmac("sha256","as-test").update("aion-studio-gate-v1").digest("hex");
 assert.equal(o.signature,createHmac("sha256",key).update(o.text).digest("hex"));assert.equal(o.kind,"scene");
 assert.ok(!JSON.stringify(s.db.sql.prepare("SELECT * FROM studio_modal_runs").all()).includes(o.pass),"only the hash of the pass is kept");
 assert.equal((await modalUsage(s.db,t0)).spent,WORST);assert.equal((await s.tick(t0+60000)).why,"running");
 assert.equal((await call(s,"0".repeat(64),"/scene?episode=3&name=s01")).status,401);
 assert.equal((await (await call(s,o.pass,"/scene?episode=3&name=s01")).arrayBuffer()).byteLength,500);
 assert.equal((await call(s,o.pass,"/clip?episode=3&name=s01",{method:"PUT",body:"no film"})).status,409);
 assert.equal((await call(s,o.pass,"/clip?episode=3&name=s01",{method:"PUT",body:film})).status,200);
 assert.equal((await done(s,o.pass,{run:o.run,seconds:70,film_seconds:5})).ok,true);
 assert.deepEqual([...s.kv.keys()],["clip:3:s01"],"the scene leaves its room");
 assert.equal((await modalUsage(s.db,t0)).spent,Math.ceil(100*RATE));
 assert.equal((await done(s,o.pass,{run:o.run,seconds:1})).error,"Unauthorized","the pass ends with the job");
 assert.equal((await s.tick(t0+120000)).why,"no_job");
});
test("the month's cap, the pauses and a missing key stop every job before it starts",async()=>{
 const s=await studio();s.episode();await modalUsage(s.db,t0);
 s.db.sql.prepare("INSERT INTO studio_modal_runs(id,month,kind,episode,name,state,cost,pass,started_at) VALUES('x','2026-12','edit',9,'','done',?,'h',0)").run(MONTH_CAP-WORST+1);
 assert.equal((await s.tick(t0)).why,"month_cap");assert.equal(s.orders.length,0);
 assert.equal((await s.tick(Date.UTC(2027,0,1))).did,"started","a new month starts from zero");
 for(const off of [{MODAL_TOKEN_SECRET:""},{AION_MODAL:"false"},{AION_PAUSED:"true"}])assert.equal((await modalTick({...s.env,...off},{now:t0})).why,"off");
});
test("a job without an answer stays counted in full, and an episode is tried twice at most",async()=>{
 const s=await studio();s.episode();s.set(()=>{throw Error("network")});let now=t0;
 assert.equal((await s.tick(now)).did,"asked");assert.equal((await s.tick(now+60000)).why,"running");
 now+=40*60000;s.set(()=>Response.json({ok:true}));assert.equal((await s.tick(now)).did,"started");
 now+=40*60000;assert.equal((await s.tick(now)).why,"no_job");assert.equal((await modalUsage(s.db,now)).spent,2*WORST);
});
test("a clear refusal costs nothing and waits half an hour",async()=>{
 const s=await studio();s.episode();s.set(()=>Response.json({ok:false}));
 assert.equal((await s.tick(t0)).did,"refused");assert.equal((await modalUsage(s.db,t0)).spent,0);
 assert.equal((await s.tick(t0+60000)).why,"refused");assert.equal((await s.tick(t0+31*60000)).did,"refused");
});
test("the Worker counts the same machine that Modal gives, without graphics cards or repeats",()=>{
 const py=readFileSync(new URL("../integrations/modal/studio_service.py",import.meta.url),"utf8");
 assert.ok(py.includes(`CORES, MEMORY_MIB, MAX_SECONDS = ${MACHINE.cores}, ${MACHINE.memoryMib}, ${MACHINE.maxSeconds}`));
 assert.ok(!/gpu/i.test(py));assert.match(py,/retries=0, max_containers=1/);
});
test("an unreadable or broken answer is no refusal",async()=>{
 for(const answer of [()=>new Response('{"ok":'),()=>new Response("",{status:502})]){
  const s=await studio();s.episode();s.set(answer);
  assert.equal((await s.tick(t0)).did,"asked");assert.equal((await modalUsage(s.db,t0)).spent,WORST);
  assert.equal(s.db.sql.prepare("SELECT COUNT(*) n FROM studio_pass").get().n,1,"the job can still report");
 }
});
test("a job edits the episode it was started for, not the oldest one",async()=>{
 const s=await studio();s.episode();s.episode();await modalUsage(s.db,t0);
 for(let i=0;i<2;i++)s.db.sql.prepare("INSERT INTO studio_modal_runs(id,month,kind,episode,name,state,cost,pass,started_at) VALUES(?,'2026-12','edit',1,'','failed',1,'h',0)").run("x"+i);
 await s.tick(t0);assert.equal(s.orders[0].episode,2);
 const job=async episode=>(await (await runnerRequest({env:s.env,request:new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+s.orders[0].pass},body:JSON.stringify({action:"job",episode})})},{now:t0+60000})).json()).job.episode;
 assert.equal(await job(2),2);assert.equal(await job(undefined),1);
});

test("a QA-approved film without a complete upload is recovered rather than lost",async()=>{
 const s=await studio();s.episode();assert.equal((await s.tick(t0)).did,"started");
 const o=s.orders[0];s.db.sql.exec("UPDATE studio_episodes SET stage='ready'");
 assert.equal((await done(s,o.pass,{run:o.run,seconds:90})).ok,true);
 const row=s.db.sql.prepare("SELECT stage,error,next_at FROM studio_episodes WHERE id=1").get();
 assert.equal(row.stage,"render");assert.equal(row.error,"video_not_delivered");
 assert.equal(s.db.sql.prepare("SELECT state FROM studio_modal_runs WHERE id=?").get(o.run).state,"failed");
 assert.equal((await s.tick(row.next_at)).did,"started");
});
test("a fully received film is not reopened even if the final Modal acknowledgement failed",async()=>{
 const s=await studio();s.episode();await s.tick(t0);const o=s.orders[0];
 const {RELEASE_SCHEMA}=await import("../src/studio-release.mjs");
 await s.db.batch(RELEASE_SCHEMA.map(q=>s.db.prepare(q)));
 s.db.sql.exec("UPDATE studio_episodes SET stage='ready'; INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(1,'v',2000,'waiting',0)");
 assert.equal((await done(s,o.pass,{run:o.run,seconds:90,error:"lost acknowledgement"})).ok,true);
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"ready");
 assert.equal(s.db.sql.prepare("SELECT state FROM studio_modal_runs").get().state,"done");
 assert.equal((await s.tick(t0+120000)).why,"no_job");
});
test("an edit that returns without passing QA counts against the automatic retry ceiling",async()=>{
 const s=await studio();s.episode();await s.tick(t0);const o=s.orders[0];
 assert.equal((await done(s,o.pass,{run:o.run,seconds:90})).ok,true);
 assert.equal(s.db.sql.prepare("SELECT state,error FROM studio_modal_runs").get().error,"render_not_accepted");
 assert.equal(s.db.sql.prepare("SELECT state FROM studio_modal_runs").get().state,"failed");
});

test("missing source art is repaired before Modal reserves compute",async()=>{
 const s=await studio();s.episode();s.db.sql.exec("DELETE FROM studio_media");
 const r=await s.tick(t0);
 assert.equal(r.did,"recovered");assert.equal(r.why,"missing_approved_picture");assert.equal(s.orders.length,0);
 assert.equal((await modalUsage(s.db,t0)).spent,0);
 assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"draw");
});
test("incomplete render contracts do not reserve any compute credits",async()=>{
 const s=await studio();s.episode();s.db.sql.exec("UPDATE studio_episodes SET body='{}'");
 const r=await s.tick(t0);assert.equal(r.why,"render_material_incomplete");
 assert.equal(s.orders.length,0);assert.equal((await modalUsage(s.db,t0)).spent,0);
 assert.equal(s.db.sql.prepare("SELECT error FROM studio_episodes").get().error,"render_material_incomplete");assert.equal(s.db.sql.prepare("SELECT stage FROM studio_episodes").get().stage,"idea");
});
