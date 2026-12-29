import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import {GENRES,TONES,PACES} from "../src/studio-wishes.mjs";
const html=fs.readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
const script=html.match(/<script>([\s\S]*)<\/script>/)[1];
const now=Date.parse("2026-12-23T22:00:00Z"),at=minutes=>new Date(now-minutes*60000).toISOString();
function dashboard(data){
 const element=()=>({classList:{remove(){},toggle(){},contains:()=>false},querySelector:()=>element(),className:""});
 const nodes=new Map();
 const document={getElementById:id=>nodes.get(id)??nodes.set(id,element()).get(id),addEventListener(){},querySelectorAll:()=>[],body:element(),hidden:true};
 const context=vm.createContext({document,location:{hash:""},matchMedia:()=>({matches:true}),scrollTo(){},setInterval(){},window:{},console});
 vm.runInContext(script,context);
 context.data={asOf:at(0),opportunities:[],totals:[],proof:[],payments:[],tasks:[],recent:[],history:[],
  runs:[{agent:"Ricercatore",status:"research_complete",started_at:at(3),finished_at:at(2),s:{}}],
  infrastructure:{ready:2,routingActive:true,managerIssues:[],providers:[{provider:"a",enabled:1,ready:true,successful_calls:3,failed_calls:0,failed:0,blocks:[]}]},...data};
 return code=>JSON.parse(vm.runInContext("d=data;JSON.stringify("+code+")",context));
}
test("blockers come from the registry and disappear when solved",()=>{
 const providers=[{provider:"openrouter",enabled:1,successful_calls:0,failed_calls:2,failed:2,blocks:[]},{provider:"groq",successful_calls:0,failed_calls:0,failed:0,blocks:["Credenziali mancanti"]}];
 const blocked=dashboard({infrastructure:{ready:0,routingActive:true,managerIssues:["Servono due motori idonei per il manager"],providers}})("blockers()");
 assert.deepEqual(blocked.map(b=>b.level),["stop","warn"]);
 assert.match(blocked[0].text,/0 motori pronti su 1 accesi · chiamate fallite in totale: 2 · 1 senza credenziali/);
 assert.deepEqual(dashboard({})("blockers()"),[]);
});
test("missing inventory and stale agents are reported, not hidden",()=>{
 const rows=dashboard({infrastructure:null,runs:[{agent:"Ricercatore",status:"research_complete",started_at:at(60),finished_at:at(59),s:{}}]})("blockers()");
 assert.ok(rows.some(b=>b.name==="Nessun ciclo di ricerca recente"&&b.level==="unknown"));
 assert.ok(rows.some(b=>b.level==="unknown"));
});
test("charts draw registry rows only and stay empty without data",()=>{
 const empty=dashboard({});
 for(const chart of ["cycleClock()","graph()"])assert.match(empty(chart),/class="empty"/,chart);
 assert.match(empty("gauges()"),/Nessun motore ha una quota misurata/);
 assert.match(dashboard({infrastructure:null})("engineComb()"),/non disponibile/);
 const history=[{agent:"Ricercatore",status:"research_complete",started_at:at(3),finished_at:at(2)},{agent:"Montatore",status:"failed",started_at:at(8),finished_at:at(7)}];
 const run=dashboard({history});
 assert.equal(run("cycleClock()").match(/data-tip/g).length,2);
});
test("growth shows unmeasured areas without a level and says when history is short",()=>{
 const run=dashboard({opportunities:[{status:"discovered",count:4}]});
 assert.match(run("growthPage()"),/Lettura dello storico in corso/);
 const row=(recent,completed,quality)=>({agent:"Ricercatore",recent,cycles:10,completed,asked:20,answered:18,leads:0,quality});
 const growth=JSON.stringify({asOf:at(0),days:14,unit:"hour",first:at(600),middle:at(300),series:[{bucket:"2026-12-23T12",cycles:10,completed:5,asked:20,answered:18,quality:.3},{bucket:"2026-12-23T21",cycles:10,completed:10,asked:20,answered:18,quality:.1}],agents:[row(0,5,.3),row(1,10,.1)],usage:[{day:"2026-12-23",ok:2,failed:9}],tasks:null});
 const areas=Object.fromEntries(run("(g="+growth+",growthAreas())").map(a=>[a.name,a]));
 assert.equal(areas.Ricerche.change,50);
 assert.ok(areas["Qualità prove"].change<0);
 assert.equal(areas.Competenze.value,null);
 assert.equal(areas["Team IA"].value,null);
 assert.equal(areas.Incassi,undefined);
 assert.equal(areas.Lavoro,undefined);
 const page=run("growthPage()");
 assert.match(page,/Storico troppo breve/);
 assert.ok(!/undefined|NaN/.test(page));
});
test("the clock joins the cycles of the same quarter of an hour",()=>{
 const history=[1,2,3].map(m=>({agent:"Ricercatore",status:m===2?"failed":"research_complete",started_at:at(m),finished_at:at(m)}));
 const html=dashboard({history})("cycleClock()");
 assert.equal(html.match(/data-tip/g).length,1);assert.match(html,/3 cicli, 1 con errore/);
});
test("every cycle takes the name of the craft it studied, and the AI monitor is on the first page",()=>{
 const run=dashboard({infrastructure:{ready:1,providers:[{provider:"groq",enabled:1,ready:true,ok:5,failed:1},{provider:"kilo",enabled:0,ready:false,ok:0,failed:0}]}});
 assert.deepEqual(run("[named('Crypto Work','Montatore'),named('Survey Agent'),named('Technology Scout')]"),["Montatore","Ciclo precedente","Cercatore di nuove IA"]);
 assert.match(run("watchPanel()"),/1 su 1[^]*Groq[^]*5 ok · 1 errori/);assert.ok(!/kilo/i.test(run("watchPanel()")));
});
test("the control centre tells a saved key from an engine that answers, and names the real reason",()=>{
 const later=Date.now()+3600000,p=x=>({infrastructure_type:"cloud",enabled:1,ready:false,ok:0,failed:0,blocks:[],...x});
 const run=dashboard({tech:{available:false},infrastructure:{ready:1,asOf:at(0),week:[],routingActive:true,providers:[
  p({provider:"groq",ready:true,ok:5,keyPresent:true}),
  p({provider:"requesty",failed:5,keyPresent:true,cooldown_until:later,last_error:"http_503",blocks:["Attesa per errore temporaneo"]}),
  p({provider:"cloudflare",failed:10,keyPresent:null,costGuard:true,reason:"Workers AI in pausa: protezione costi separati del piano Paid",blocks:["Attesa per errore temporaneo"]}),
  p({provider:"kilo",ready:true,failed:5,keyPresent:null}),
  p({provider:"gonka",enabled:0,keyPresent:false,reason:"Secret mancante"})],
  scoutCatalog:{candidates:[{provider:"nvidia",name:"NVIDIA",keyPresent:true,reason:"licenza da verificare"}]}}});
 const rows=Object.fromEntries(run("enginePanel()").match(/<tr>[^]*?<\/tr>/g).slice(1).map(r=>[r.match(/<b>(.*?)<\/b>/)[1],r]));
 assert.match(rows.Groq,/Risponde[^]*Salvata/);
 assert.match(rows.Requesty,/A riposo[^]*riprova alle[^]*servizio non disponibile \(503\)[^]*Salvata/);
 assert.match(rows["Workers AI"],/Spenta[^]*canone Cloudflare[^]*Non serve/);
 assert.match(rows["Gonka Broker"],/Spenta[^]*Assente/);
 assert.match(rows.NVIDIA,/Spenta[^]*licenza da verificare[^]*Salvata/);
 assert.equal(run("awake()+'/'+fleet().length"),"1/3");assert.match(rows.Kilo,/Da riprovare/);
 const page=run("controlPage()");assert.ok(!/undefined|NaN|\[object/.test(page));assert.match(page,/Costi e consumi/);assert.match(page,/data-focus/);
});
test("the cost guard is read by itself and says what stopped the work",()=>{
 const limits={rows_read:100,rows_written:100,requests:100,cpu_ms:100,storage_bytes:4e9,daily_read:10,daily_written:10},used={rows_read:20,rows_written:10,requests_estimate:5,cpu_ms_estimate:5,storage_bytes:2e7,daily_read:9,daily_written:1};
 const see=(x,code)=>dashboard({})("(guard="+JSON.stringify({plan:"paid",limits,used,reasons:[],paused:false,...x})+","+code+")");
 assert.match(see({},"guardPanel()"),/Sotto le soglie[^]*9 su 10/);assert.equal(see({},"guardPeak()"),90);
 assert.match(see({paused:true,reasons:["daily_d1_limit"]},"guardPanel()"),/Lavori sospesi/);assert.match(see({paused:true,reasons:["daily_d1_limit"]},"guardWhy()"),/di oggi/);
 assert.match(see({used:null,paused:true,reasons:["telemetry_unavailable"]},"guardPanel()"),/Misure non disponibili/);
 assert.match(dashboard({})("guardPanel()"),/Lettura in corso/);
});
const story={id:4,kind:"season",idea:"Una <b>orologiaia</b>",total:3,stage:"active",made:1,error:null,created_at:now,people:[{name:"Mira",episode:-4,media:"ref-1",drawn:false}],
 plan:{titolo:"L'ultimo minuto",mondo:"Una città di orologi",protagonisti:[{nome:"Mira",carattere:"testarda"}],filo:"Un filo",episodi:["a","b","c"]}};
const studio=x=>"st="+JSON.stringify({available:true,series:"Il Tram di Mezzanotte",every_days:3,needed:2,doing:null,next_start:now,stages:["idea","draw","ready"],images:{used:0,limit:1,made:0},training:[],stories:[story],own:{title:"Il Tram di Mezzanotte",world:"Vespera",people:[{name:"Nina",episode:0,media:"ref-Nina",drawn:true}]},
 roles:[{id:"ricercatore",name:"Ricercatore",does:"x",sessions:2,studied:1,lessons:["Una regola"],engines:[],working:false}],
 episodes:[{id:9,story:4,number:1,stage:"ready",title:"Il primo giro",error:null,created_at:now,idea:{gancio:"g",ospite:{nome:"Ivo"}},script:[{chi:"Ospite",testo:"Ciao"}],sound:{musica:{atmosfera:"tesa",tempo:80},righe:[{suono:"rain"}]},summary:"Mira parte.",checks:{},release:null,report:null,pictures:["s01"],preview:false,guest:true}],...x});
test("Master's idea can be written and followed, and the archive holds only the studio's things",()=>{
 const run=dashboard({focus:{focus:"all"}}),see=(code,x)=>run("("+studio(x)+","+code+")");
 const home=see("ideaPanel()");assert.match(home,/id="idea"/);assert.match(home,/data-kind="season"/);assert.match(home,/1 episodio pronto su 3/);assert.match(home,/data-stop="4"/);assert.match(home,/&#60;b&#62;orologiaia/);
 assert.match(see("episodesPanel()"),/L&#39;ultimo minuto · episodio 1 di 3/);
 for(const shelf of ["episodes","stories","cast","art","sound","lessons"]){const page=run("("+studio()+",shelf='"+shelf+"',archivePage())"),none=run("("+studio({episodes:[],stories:[],roles:[]})+",archivePage())");for(const x of [page,none])assert.ok(!/undefined|NaN|null/.test(x),shelf)}
 assert.match(run("(shelf='sound',archivePage())"),/class="empty"/);
 for(const old of ["Opportunità","AIONC","Faucet","Pool","Wallet","Contabilità'"])assert.ok(!Object.values(run("pages")).includes(old));
 assert.ok(!/href="#(?:work|chain|target|task|wallet|coin|spark)"|link\('(?:work|chain|target|task|wallet|coin|spark)'/.test(html),"no link to a page that is gone");
 assert.match(dashboard({focus:{focus:"paused"}})("pauseButton()"),/data-focus="all"/);
});

test("the detailed part of an idea is optional, follows the number of episodes and keeps what was written",()=>{
 const run=dashboard({}),see=code=>run("("+studio()+","+code+")");
 assert.deepEqual(run("wishLists"),{genere:GENRES,tono:TONES,ritmo:PACES});
 assert.match(see("ideaPanel()"),/<details class="wishes"[^>]*><summary>Aggiungi dettagli <small id="wish-count">facoltativi/);
 assert.equal(see("(draft.kind='short',ideaPanel())").match(/data-wish="episodi/g).length,1);assert.equal(see("(draft.kind='season',draft.episodes=4,ideaPanel())").match(/data-wish="episodi/g).length,4);
 const page=see("(setWish('personaggi.0.nome','<i>Mira'),setWish('ritmo','veloce'),ideaPanel())");assert.match(page,/value="&#60;i&#62;Mira"/);assert.match(page,/value="veloce" selected/);assert.match(page,/2 compilati/);
 const line=run("(draft.wishes=noWishes(),storyLine("+JSON.stringify({...story,wishes:{ritmo:"veloce",personaggi:[{nome:"<b>Mira"}],episodi:[{episodio:2,cosa_succede:"Fuga"}]}})+"))");assert.match(line,/Le tue richieste/);assert.match(line,/&#60;b&#62;Mira/);assert.match(line,/Episodio 2<\/b> · Fuga/);assert.ok(!/undefined|null/.test(line));
});


test("provider counts separate registry, setup, enablement, proof, now and today",()=>{
 const p=(provider,rest)=>({provider,infrastructure_type:"cloud",...rest});
 const run=dashboard({infrastructure:{providers:[
 p("a",{configured:true,enabled:1,ready:true,successful_calls:1,ok:1}),
 p("b",{configured:true,enabled:1,ready:true,successful_calls:0}),
 p("c",{configured:true,enabled:0,successful_calls:3}),
 p("d",{configured:false,enabled:0}),
 p("e",{infrastructure_type:"service",configured:true,enabled:1,ready:true,successful_calls:1,ok:1})
 ]}});
 assert.deepEqual(run("engineCounts()"),{catalogued:4,services:1,configured:3,enabled:2,tested:2,ready:1,today:1});
 assert.deepEqual(run("engineState(d.infrastructure.providers[1])"),["warn","Test da completare"]);
});

test("production waits do not create a false agent-stall alert; real roles remain visible",()=>{
 const run=dashboard({focus:{focus:"all"},runs:[{agent:"Ricercatore",status:"research_complete",started_at:at(60),finished_at:at(59),s:{}}]});
 const state={control:{mode:"production"},project_focus:{episode:9,title:"Episode",stage:"draw",next_at:Date.now()+3600000,error:"horde_provider_cooling"},roles:[{id:"disegnatore",name:"Disegnatore",production_ready:true,sessions:2,studied:1,lessons:[],engines:[]},{id:"sceneggiatore",name:"Sceneggiatore",production_ready:true,sessions:2,studied:1,lessons:[],engines:[]}]};
 const see=x=>run("("+studio(state)+",studioFresh=true,"+x+")");
 assert.equal(see("stalled()"),false);
 assert.ok(!see("blockers()").some(x=>x.name==="Nessun ciclo di ricerca recente"));
 assert.match(see("operationalAgents()"),/Disegnatore[^]*Attende una risorsa[^]*Sceneggiatore[^]*Disponibile/);
 assert.match(see("operationalAgents()"),/Assegnazioni operative/);
});

test("profession city renders nine buildings and distinguishes attempted from untested providers",()=>{
 const roles=Array.from({length:8},(_,id)=>({id,name:"Role "+id}));
 const view=dashboard({studio:{roles,city:{images:{team:["Horde","PixelSter","Free.ai"],results:{Horde:{ok:false,at:now},PixelSter:{ok:true,at:now}}}}}})("(st=data.studio,professionCity())");
 assert.equal(view.match(/class="office"/g).length,9);
 assert.equal(view.match(/class="citizen"/g).length,3);
 assert.match(view,/Horde · Tentativo fallito/);
 assert.match(view,/PixelSter · Risposta valida/);
 assert.match(view,/Free.ai · Da provare/);
});

test("Studio hero shows 2D specialists and excludes backups from counts, replacing the tram",()=>{
 const city={images:{team:["PixelSter"]},vision:{team:[]},ricercatore:{team:["groq","other"],specialists:["groq"],usage:{groq:{tokens:800,valid:2,measured:3}}}};
 const page=dashboard({})("("+studio({city})+",studioHero())");
 assert.doesNotMatch(page,/class="tram"|undefined|NaN/);
 assert.equal(page.match(/class="doll"/g).length,2);
 assert.match(page,/1 riserva compatibile/);assert.match(page,/400 · 2 valide su 3 misurate/);
 assert.match(page,/Ruoli scoperti/);assert.match(page,/Revisori visivi/);
});

test("Studio keeps unchanged city and form nodes across production refreshes",()=>{
 const run=dashboard({});
 assert.deepEqual(run(`(()=>{
  let writes=0;
  document.createElement=()=>({children:[],style:{},setAttribute(){},hasAttribute(){return true},append(n){this.children.push(n)},set innerHTML(x){writes++}});
  const out={replaceChildren(n){this.firstElementChild=n}};
  updateStudio(out,['hero','city','form']);
  const city=out.firstElementChild.children[1];
  updateStudio(out,['hero 2','city','form']);
  updateStudio(out,['hero 2','city','form']);
  return [writes,city===out.firstElementChild.children[1]];
 })()`),[4,true]);
});

test("Studio shows saved images separately from approvals and preserves failure explanations",()=>{
 const city={images:{team:[],quality:{}},ricercatore:{team:["groq"],incidents:[{provider:"groq",reason:"timeout",at:now}]}};
 const episode={id:14,title:"Studio",stage:"draw",pictures:["s01","s02","s03"],script:Array(30).fill({}),scene_status:{s01:"rejected",s02:"rejected",s03:"review"}};
 const page=dashboard({})("("+studio({city,episodes:[episode]})+",studioHero())");
 assert.match(page,/0 approvati · 3 salvati su 30/);
 assert.match(page,/Ultimi errori/);assert.match(page,/timeout/);
});
