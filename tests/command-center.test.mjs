import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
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
  infrastructure:{ready:2,routingActive:true,managerIssues:[],providers:[{provider:"a",successful_calls:3,failed_calls:0,failed:0,blocks:[]}]},...data};
 return code=>JSON.parse(vm.runInContext("d=data;JSON.stringify("+code+")",context));
}
test("blockers come from the registry and disappear when solved",()=>{
 const providers=[{provider:"openrouter",successful_calls:0,failed_calls:2,failed:2,blocks:[]},{provider:"groq",successful_calls:0,failed_calls:0,failed:0,blocks:["Credenziali mancanti"]}];
 const blocked=dashboard({infrastructure:{ready:0,routingActive:true,managerIssues:["Servono due motori idonei per il manager"],providers}})("blockers()");
 assert.deepEqual(blocked.map(b=>b.level),["stop","warn"]);
 assert.match(blocked[0].text,/0 motori pronti su 2 · chiamate fallite in totale: 2 · 1 senza credenziali/);
 assert.deepEqual(dashboard({})("blockers()"),[]);
});
test("missing inventory and stale agents are reported, not hidden",()=>{
 const rows=dashboard({infrastructure:null,runs:[{agent:"Ricercatore",status:"research_complete",started_at:at(60),finished_at:at(59),s:{}}]})("blockers()");
 assert.ok(rows.some(b=>b.name==="Gli agenti non partono"));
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
 assert.match(run("watchPanel()"),/1 su 2[^]*groq[^]*5 ok · 1 errori/);assert.ok(!/kilo/.test(run("watchPanel()")));
});
const story={id:4,kind:"season",idea:"Una <b>orologiaia</b>",total:3,stage:"active",made:1,error:null,created_at:now,people:[{name:"Mira",episode:-4,media:"ref-1",drawn:false}],
 plan:{titolo:"L'ultimo minuto",mondo:"Una città di orologi",protagonisti:[{nome:"Mira",carattere:"testarda"}],filo:"Un filo",episodi:["a","b","c"]}};
const studio=x=>"st="+JSON.stringify({available:true,series:"Il Tram di Mezzanotte",every_days:3,needed:2,doing:null,next_start:now,stages:["idea","draw","ready"],images:{used:0,limit:1,made:0},training:[],stories:[story],own:{title:"Il Tram di Mezzanotte",world:"Vespera",people:[{name:"Nina",episode:0,media:"ref-Nina",drawn:true}]},
 roles:[{id:"ricercatore",name:"Ricercatore",does:"x",sessions:2,studied:1,lessons:["Una regola"],engines:[],working:false}],
 episodes:[{id:9,story:4,number:1,stage:"ready",title:"Il primo giro",error:null,created_at:now,idea:{gancio:"g",ospite:{nome:"Ivo"}},script:[{chi:"Ospite",testo:"Ciao"}],sound:{musica:{atmosfera:"tesa",tempo:80},righe:[{suono:"rain"}]},summary:"Mira parte.",checks:{},release:null,report:null,pictures:["s01"],preview:false,guest:true}],...x});
test("Mirko's idea can be written and followed, and the archive holds only the studio's things",()=>{
 const run=dashboard({focus:{focus:"all"}}),see=(code,x)=>run("("+studio(x)+","+code+")");
 const home=see("ideaPanel()");assert.match(home,/id="idea"/);assert.match(home,/data-kind="season"/);assert.match(home,/1 episodio pronto su 3/);assert.match(home,/data-stop="4"/);assert.match(home,/&#60;b&#62;orologiaia/);
 assert.match(see("episodesPanel()"),/L&#39;ultimo minuto · episodio 1 di 3/);
 for(const shelf of ["episodes","stories","cast","art","sound","lessons"]){const page=run("("+studio()+",shelf='"+shelf+"',archivePage())"),none=run("("+studio({episodes:[],stories:[],roles:[]})+",archivePage())");for(const x of [page,none])assert.ok(!/undefined|NaN|null/.test(x),shelf)}
 assert.match(run("(shelf='sound',archivePage())"),/class="empty"/);
 for(const old of ["Opportunità","AIONC","Faucet","Pool","Wallet","Contabilità'"])assert.ok(!Object.values(run("pages")).includes(old));
 assert.ok(!/href="#(?:work|chain|target|task|wallet|coin|spark)"|link\('(?:work|chain|target|task|wallet|coin|spark)'/.test(html),"no link to a page that is gone");
 assert.match(dashboard({focus:{focus:"paused"}})("pauseButton()"),/data-focus="all"/);
});
