import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {parseDescription,sanitizePlan,DESCRIBE_EXAMPLES} from "../src/describe-plan.mjs";
import {database} from "./helpers/d1.mjs";
import {describePreview,queueDescribedJob,queueEngineJob,claimEngineJob,
 describeWithOptionalAi,controlPanelRequest,controlSnapshot,engineLiveSnapshot,
 reportEngineLive,ENGINE25D_PATH} from "../src/control-panel.mjs";

test("esempio 1: cavernicolo contro gorilla in arena, mossa speciale, 25 s",()=>{
 const p=parseDescription(
  "cavernicolo contro gorilla nell'arena, vince il cavernicolo con una mossa speciale, 25 secondi");
 assert.equal(p.mode,"arena");
 assert.equal(p.human,"cavernicolo");assert.equal(p.monster,"gorilla");
 assert.equal(p.setting.id,"arena");
 assert.equal(p.winner.id,"cavernicolo");
 assert.equal(p.special_move,"mossa speciale");
 assert.equal(p.duration,25);
 assert.equal(p.params.winner,"umano");
 assert.equal(p.params.mode,"arena");
 assert.ok(p.beats.length>=4&&p.beats.at(-1).until===25);
 assert.equal(p.question,null);
});

test("esempio 2: gara nel vulcano, criceto vince al fotofinish",()=>{
 const p=parseDescription("gara nel vulcano, il criceto vince al fotofinish");
 assert.equal(p.mode,"gara");
 assert.equal(p.setting.id,"vulcano");
 assert.equal(p.winner.id,"criceto");
 assert.match(p.outcome,/fotofinish/);
 assert.equal(p.params.theme,"vulcano");
 assert.equal(p.params.winner,"criceto");
 assert.equal(p.params.replay,"si");
 assert.ok(p.defaults.some(d=>d.startsWith("durata")));
});

test("esempio 3: episodio caccia con ruoli capiti",()=>{
 const p=parseDescription(
  "episodio caccia: due cavernicoli, bufalo, tigre che guarda, scimmie che rubano la preda");
 assert.equal(p.mode,"cartone");assert.equal(p.template,"caccia");
 const byId=Object.fromEntries(p.characters.map(c=>[c.id,c]));
 assert.equal(byId.cavernicolo.count,2);
 assert.equal(byId.cavernicolo.role,"cacciatore");
 assert.equal(byId.bufalo.role,"preda");
 assert.equal(byId.tigre.role,"osserva e aspetta");
 assert.equal(byId.scimmie.role,"rubano la preda");
 assert.equal(byId.gorilla,undefined); // le scimmie non sono un gorilla
 assert.equal(p.setting.id,"savana");
 assert.equal(p.params.story_template,"caccia");
});

test("varianti e refusi: sinonimi, numeri in lettere, perde X, notte",()=>{
 const typo=parseDescription("caverniccolo contro gorila, vince il gorila, venticinque secondi");
 assert.equal(typo.mode,"arena");assert.equal(typo.winner.id,"gorilla");
 assert.equal(typo.duration,25);assert.equal(typo.params.winner,"mostro");
 const lose=parseDescription("cavaliere contro drago di notte, perde il cavaliere, mezzo minuto, orizzontale");
 assert.equal(lose.winner.id,"drago");assert.equal(lose.lighting,"notte");
 assert.equal(lose.duration,30);assert.equal(lose.format,"orizzontale");
 const duck=parseDescription("corsa nelle caramelle, la papera vince con lo scatto finale, divertente, corto");
 assert.equal(duck.mode,"gara");assert.equal(duck.winner.id,"papera");
 assert.equal(duck.setting.id,"caramelle");assert.equal(duck.mood,"festa");
 assert.equal(duck.duration,15);assert.equal(duck.special_move,"scatto finale");
 const ep=parseDescription("episodio 3 salvataggio sulla spiaggia al tramonto, quaranta secondi");
 assert.equal(ep.template,"salvataggio");assert.equal(ep.episode,3);
 assert.equal(ep.duration,40);assert.equal(ep.lighting,"tramonto");
 const contest=parseDescription("gara di ballo nelle caramelle");
 assert.equal(contest.template,"contest"); // non una corsa
 const hunt=parseDescription("episodio caccia cavernicolo contro gorilla, chi mangia stasera, 25 secondi");
 assert.equal(hunt.template,"caccia"); // "contro" non lo trasforma in arena
});

test("mai bloccante: descrizione vaga -> piano sensato + una sola domanda",()=>{
 const p=parseDescription("fai un video bello");
 assert.equal(p.mode,"presentazione");
 assert.ok(p.question&&p.question.options.length>=2);
 assert.ok(p.params.title&&p.duration>0);
 const answered=parseDescription("fai un video bello",p.question.options[0].overrides);
 assert.equal(answered.mode,"arena");
 const empty=parseDescription("");
 assert.ok(empty.title&&empty.beats.length);
});

test("chip di modifica: durata, formato, vincitore via override",()=>{
 const p=parseDescription("gara nel vulcano, il criceto vince al fotofinish",
  {duration:15,format:"quadrato",winner:"papera"});
 assert.equal(p.duration,15);assert.equal(p.format,"quadrato");
 assert.equal(p.winner.id,"papera");assert.equal(p.params.winner,"papera");
 assert.equal(p.beats.at(-1).until,15);
});

test("anteprima + accodamento: il job porta descrizione e piano capito",async()=>{
 const db=database();
 const preview=describePreview({description:DESCRIBE_EXAMPLES[0]});
 assert.equal(preview.plan.mode,"arena");
 assert.match(preview.summary,/Cavernicolo vs Gorilla/);
 const job=await queueDescribedJob(db,{description:DESCRIBE_EXAMPLES[1]});
 assert.equal(job.state,"queued");
 assert.equal(job.plan.winner.id,"criceto");
 const claimed=await claimEngineJob(db,{runner:"pc"},1000);
 assert.equal(claimed.job.params.mode,"gara");
 assert.equal(claimed.job.params.winner,"criceto");
 assert.match(claimed.job.params.description,/fotofinish/);
 assert.equal(claimed.job.params.plan.title,"Gran Premio del vulcano");
 assert.equal(claimed.job.params.plan.outcome,"vince Criceto al fotofinish");
 const snap=await controlSnapshot({DB:db},2000);
 assert.equal(snap.engineJobs[0].params.plan.mode,"gara");
 // Anche queueEngineJob con sola descrizione passa dal parser.
 const job2=await queueEngineJob(db,{description:DESCRIBE_EXAMPLES[2]},3000);
 assert.equal(job2.plan.template,"caccia");
});

test("endpoint describe: solo dashboard, anteprima senza job, poi coda",async()=>{
 const db=database();
 const env={DB:db,AION_VIEW_TOKEN:"dash",ENGINE_RUNNER_TOKEN:"runner"};
 const call=(auth,body)=>controlPanelRequest({env,request:new Request(
  "https://x"+ENGINE25D_PATH,{method:"POST",
   headers:{Authorization:"Bearer "+auth,"Content-Type":"application/json"},
   body:JSON.stringify(body)})},10000);
 assert.equal((await call("runner",{action:"describe",description:"gara"})).status,401);
 const prev=await (await call("dash",{action:"describe",
  description:"cavernicolo contro gorilla, vince il gorilla, 20 secondi"})).json();
 assert.equal(prev.plan.winner.id,"gorilla");
 const queued=await (await call("dash",{action:"describe-queue",
  description:"cavernicolo contro gorilla, vince il gorilla, 20 secondi"})).json();
 assert.equal(queued.state,"queued");assert.equal(queued.plan.duration,20);
});

test("monitor live mostra piano capito e fasi, anche con runner vecchio",async()=>{
 const db=database();
 const job=await queueDescribedJob(db,{description:DESCRIBE_EXAMPLES[0]},1000);
 await claimEngineJob(db,{runner:"pc"},2000);
 // Il runner vecchio riporta solo fase/brief: il piano viene dai metadati job.
 await reportEngineLive(db,{job:{id:String(job.id),title:"Cavernicolo vs Gorilla"},
  mode:"arena",phase:"render",status:"running",percent:40},3000);
 const snap=await engineLiveSnapshot({DB:db},4000);
 assert.equal(snap.live,true);
 assert.equal(snap.state.phase,"render");
 assert.equal(snap.state.plan.title,"Cavernicolo vs Gorilla");
 assert.equal(snap.state.plan.winner.id,"cavernicolo");
 assert.match(snap.state.description,/mossa speciale/);
 assert.equal(snap.queuedJobs[0].plan.mode,"arena");
 assert.match(snap.queuedJobs[0].summary,/25 s/);
});

test("IA gratuita solo manuale opzionale: spenta o rotta -> piano procedurale",async()=>{
 const db=database();
 const off=await describeWithOptionalAi({DB:db},
  {description:DESCRIBE_EXAMPLES[1]},1000);
 assert.equal(off.ai.used,false);
 assert.equal(off.plan.winner.id,"criceto"); // piano pronto comunque
 const env={DB:db,AION_STORYBOARD_AI:"true",AION_STORYBOARD_DAILY_CAP:"2",
  AI:{run:async()=>({response:JSON.stringify({title:"Fotofinish sul vulcano",
   beats:["Partenza","Sorpassi","Fotofinish del criceto"]})})}};
 const on=await describeWithOptionalAi(env,{description:DESCRIBE_EXAMPLES[1]},2000);
 assert.equal(on.ai.used,true);
 assert.equal(on.plan.title,"Fotofinish sul vulcano");
 assert.equal(on.plan.beats.length,3);
 assert.equal(on.plan.params.lines.length,3);
 const broken={...env,AI:{run:async()=>({response:"boh"})}};
 const fb=await describeWithOptionalAi(broken,{description:DESCRIBE_EXAMPLES[1]},3000);
 assert.equal(fb.ai.used,false);
 assert.equal(fb.plan.title,"Gran Premio del vulcano");
});

test("sanitizePlan limita i metadati del job",()=>{
 assert.equal(sanitizePlan(null),null);
 const p=sanitizePlan({title:"X".repeat(500),mode:"gara",duration:9999,
  beats:Array.from({length:50},()=>({at:0,until:1,label:"y".repeat(500)})),
  characters:Array.from({length:50},()=>({id:"a",name:"b",count:99,role:"c"}))});
 assert.equal(p.title.length,120);assert.equal(p.duration,120);
 assert.equal(p.beats.length,10);assert.equal(p.characters.length,8);
});

test("sito: scatola descrizione primaria, esempi, chip, conferma in coda",()=>{
 const html=readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
 for(const text of ["Descrivi il video che vuoi","describe-form","describe-text",
  "data-describe-example","Ho capito così","data-plan-chip","describe-queue",
  "Va bene così · metti in coda","Comandi manuali (solo se li vuoi)",
  "Piano capito dalla descrizione","describe-ai"])
  assert.ok(html.includes(text),text);
 // La descrizione viene prima dei comandi manuali nella pagina motore.
 assert.ok(html.indexOf("describePanel()")<html.indexOf("Comandi manuali"));
});
