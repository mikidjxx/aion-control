import test from "node:test";
import assert from "node:assert/strict";
import {database} from "./helpers/d1.mjs";
import {classifyEngineJob,fuelPlan,fuelCacheKey,renderLightSvg,alwaysOnTick,alwaysOnState,
 planSeries,audienceCheck,storageBudget,FUEL_SOURCES} from "../src/engine-alwayson.mjs";
import {queueEngineJob,retryEngineJob,controlSnapshot,engineLiveSnapshot} from "../src/control-panel.mjs";

const kv=()=>{const m=new Map();return {map:m,
 async put(k,v){m.set(k,v)},async get(k){return m.get(k)??null}}};

test("classificazione: presentazione breve leggera, arena/gara/lungo/premium pesanti",()=>{
 assert.equal(classifyEngineJob({mode:"presentazione",duration:12}).light,true);
 for(const p of [{mode:"arena",duration:12},{mode:"gara",duration:12},{mode:"cartone",duration:12},
  {mode:"presentazione",duration:30},{mode:"presentazione",duration:10,render_quality:"premium"}])
  assert.equal(classifyEngineJob(p).light,false,JSON.stringify(p));
 assert.match(classifyEngineJob({mode:"arena"}).reasons.join(" "),/arena/);
});

test("fuel-router: ogni fase ha carburante, manuale resta manuale, cache deterministica",()=>{
 const plan=fuelPlan({title:"Ep 1",mode:"arena",theme:"vulcano",seed:7});
 assert.equal(plan.length,8);
 assert.ok(plan.every(f=>f.source&&f.cacheKey.startsWith("fuel/")));
 const layout=plan.find(f=>f.phase==="layout_timing");
 assert.ok(layout.alternatives.some(a=>a.id==="pollinations-classic"&&a.mode==="manuale"));
 assert.ok(FUEL_SOURCES.find(s=>s.id==="modal").mode==="bloccato");
 assert.ok(FUEL_SOURCES.find(s=>s.id==="github-actions").mode==="escluso");
 assert.equal(fuelCacheKey("background",{a:1,b:2}),fuelCacheKey("background",{b:2,a:1}));
 assert.notEqual(fuelCacheKey("background",{a:1}),fuelCacheKey("background",{a:2}));
});

test("render leggero SVG: animato, deterministico, testo escapato",()=>{
 const a=renderLightSvg({title:"Ciao <b>AION</b>",lines:["Pronti?","Via!"],duration:10,seed:3,mood:"notte"});
 assert.equal(a,renderLightSvg({title:"Ciao <b>AION</b>",lines:["Pronti?","Via!"],duration:10,seed:3,mood:"notte"}));
 assert.match(a,/<animate/);assert.match(a,/Pronti\?/);assert.doesNotMatch(a,/<b>AION<\/b>/);
 assert.ok(a.length<20000);
});

test("always-on: job leggero completato dal cloud a runner spento, pesante aspetta",async()=>{
 const db=database(),env={DB:db,VIDEO:kv()};
 const heavy=await queueEngineJob(db,{title:"Arena",mode:"arena",duration:20},1000);
 const light=await queueEngineJob(db,{title:"Saluto",mode:"presentazione",duration:10,lines:["Ciao!","Via!"]},2000);
 assert.equal(heavy.classification.light,false);assert.equal(light.classification.light,true);
 const out=await alwaysOnTick(env,100000);
 assert.equal(out.did,"cloud-render");assert.equal(out.job,light.id);
 const row=await db.prepare("SELECT state,result,runner FROM engine25d_jobs WHERE id=?").bind(light.id).first();
 assert.equal(row.state,"done");assert.equal(row.runner,"cloud-always-on");
 const result=JSON.parse(row.result);
 assert.equal(result.kind,"cloud-svg");assert.ok(result.import_id>0);assert.ok(result.fuel.length===8);
 const imp=await db.prepare("SELECT filename,stored,state,purpose,note FROM video_imports WHERE id=?").bind(result.import_id).first();
 assert.match(imp.filename,/\.svg$/);assert.equal(imp.stored,1);assert.equal(imp.purpose,"archive");
 assert.match(imp.note,/non è l'MP4 premium/);
 assert.equal(env.VIDEO.map.size,1);
 const heavyRow=await db.prepare("SELECT state FROM engine25d_jobs WHERE id=?").bind(heavy.id).first();
 assert.equal(heavyRow.state,"queued"); // pesante: mai finto completamento cloud
 const st=await alwaysOnState(env,101000);
 assert.equal(st.mode,"in-attesa-runner");assert.equal(st.queuedHeavy,1);assert.equal(st.cloudUsedToday,1);
 // Riprova promuove la versione cloud a MP4 premium col runner.
 const retry=await retryEngineJob(db,{id:light.id},102000);
 assert.equal(retry.state,"queued");
});

test("always-on: runner libero online non viene derubato; quota finita aspetta",async()=>{
 const db=database(),env={DB:db,VIDEO:kv(),AION_CLOUD_LIGHT_DAILY_CAP:"1"};
 await queueEngineJob(db,{title:"Uno",duration:8},1000);
 await db.prepare("INSERT INTO engine_runner(id,name,state,current_job,updated_at) VALUES(1,'pc','idle',NULL,?)").bind(50000).run();
 const idle=await alwaysOnTick(env,55000);
 assert.equal(idle.did,"watchdog");assert.equal(idle.state,"runner-libero-prende-lui");
 const done=await alwaysOnTick(env,200000); // runner ormai offline
 assert.equal(done.did,"cloud-render");
 await queueEngineJob(db,{title:"Due",duration:8},201000);
 const capped=await alwaysOnTick(env,202000);
 assert.equal(capped.did,"waiting-quota");
 const st=await alwaysOnState(env,203000);
 assert.equal(st.mode,"in-attesa-quota");assert.equal(st.cloudQuotaLeft,0);
 assert.ok(st.warnings.some(w=>/Quota render cloud/.test(w)));
});

test("watchdog: lease scaduto recuperato senza claim del runner",async()=>{
 const db=database(),env={DB:db,VIDEO:kv()};
 const job=await queueEngineJob(db,{title:"Arena",mode:"arena"},1000);
 await db.prepare("UPDATE engine25d_jobs SET state='running',attempts=1,runner='pc',lease_until=2000 WHERE id=?").bind(job.id).run();
 const out=await alwaysOnTick(env,100000);
 assert.equal(out.requeued,1);
 assert.equal((await db.prepare("SELECT state FROM engine25d_jobs WHERE id=?").bind(job.id).first()).state,"queued");
});

test("snapshot pannello/live espongono always-on e classe job",async()=>{
 const db=database(),env={DB:db,VIDEO:kv()};
 await queueEngineJob(db,{title:"Saluto",duration:8},1000);
 const snap=await controlSnapshot(env,2000);
 assert.equal(snap.alwaysOn.active,true);
 assert.equal(snap.engineJobs[0].classification.light,true);
 const live=await engineLiveSnapshot(env,3000);
 assert.equal(live.alwaysOn.queuedLight,1);
 assert.equal(live.queuedJobs[0].classification.route,"cloud-always-on");
 assert.equal(live.queuedJobs[0].fuel.length,8);
});

test("planner serie, audience e budget storage",()=>{
 const slate=planSeries({episodes:6,start:"2027-01-04",heavyPerDay:1,lightPerDay:2});
 assert.equal(slate.length,6);
 assert.ok(slate[1].payoff.includes(slate[0].cliffhanger.slice(0,20)));
 assert.ok(slate.every(e=>e.poll&&e.date&&e.renderBudget));
 const dates=slate.map(e=>e.date);assert.deepEqual(dates,[...dates].sort());
 const aud=audienceCheck({title:"AION contro il gorilla",lines:["Chi vincerà stasera?","Pronti, via!"],duration:12});
 assert.ok(aud.checks.find(c=>c.id==="hook-2s").ok);
 assert.ok(aud.variants.length>=2);
 const budget=storageBudget({filmBytes:90,budgetBytes:100,imports:3,cloudJobsToday:20,cloudCap:20});
 assert.equal(budget.usedPct,90);assert.equal(budget.warnings.length,2);
});
