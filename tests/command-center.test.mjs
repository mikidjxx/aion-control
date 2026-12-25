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
test("chain stops at the first step nobody reached",()=>{
 const run=dashboard({opportunities:[{status:"discovered",count:59}],totals:[{stage:"discovered",count:7}]});
 assert.deepEqual(run("chain()"),{counts:[59,0,0,0,0,0,0],last:0,halt:1});
 assert.equal(run("haltText()"),"59 opportunità trovate, nessuna dichiarata idonea.");
 assert.equal(run("chainPanel()").match(/Si ferma qui/g).length,1);
 assert.deepEqual(dashboard({})("chain()"),{counts:[0,0,0,0,0,0,0],last:-1,halt:0});
});
test("a paid status without proof is never shown as income",()=>{
 const run=dashboard({opportunities:[{status:"paid",count:1},{status:"rejected",count:2}],payments:[{currency:"EUR",count:1}]});
 assert.deepEqual(run("chain()"),{counts:[3,1,1,1,1,1,0],last:5,halt:6});
 assert.ok(run("blockers()").some(b=>b.level==="stop"&&b.name==="Nessun incasso provato"));
});
test("blockers come from the registry and disappear when solved",()=>{
 const providers=[{provider:"openrouter",successful_calls:0,failed_calls:2,failed:2,blocks:[]},{provider:"groq",successful_calls:0,failed_calls:0,failed:0,blocks:["Credenziali mancanti"]}];
 const blocked=dashboard({opportunities:[{status:"discovered",count:4}],infrastructure:{ready:0,routingActive:true,managerIssues:["Servono due motori idonei per il manager"],providers}})("blockers()");
 assert.deepEqual(blocked.map(b=>b.level),["stop","stop","warn","wait"]);
 assert.match(blocked[0].text,/0 motori pronti su 2 · chiamate fallite in totale: 2 · 1 senza credenziali/);
 assert.deepEqual(dashboard({opportunities:[{status:"paid",count:1}],proof:[{currency:"EUR",count:1}]})("blockers()"),[]);
});
test("missing inventory and stale agents are reported, not hidden",()=>{
 const rows=dashboard({infrastructure:null,runs:[{agent:"Ricercatore",status:"research_complete",started_at:at(60),finished_at:at(59),s:{}}]})("blockers()");
 assert.ok(rows.some(b=>b.name==="Gli agenti non partono"));
 assert.ok(rows.some(b=>b.level==="unknown"));
});
test("charts draw registry rows only and stay empty without data",()=>{
 const empty=dashboard({});
 for(const chart of ["cycleClock()","discoveryChart()","graph()","sourceHeat()"])assert.match(empty(chart),/class="empty"/,chart);
 assert.match(empty("gauges()"),/Nessun motore ha una quota misurata/);
 assert.match(dashboard({infrastructure:null})("engineComb()"),/non disponibile/);
 const history=[{agent:"Ricercatore",status:"research_complete",started_at:at(3),finished_at:at(2)},{agent:"Montatore",status:"failed",started_at:at(8),finished_at:at(7)}];
 const recent=[{agent:"Ricercatore",status:"discovered",created_at:"2026-12-23 21:30:00"},{agent:"Ricercatore",status:"discovered",created_at:"2026-12-20 21:30:00"}];
 const run=dashboard({history,recent});
 assert.equal(run("cycleClock()").match(/data-tip/g).length,2);
 assert.match(run("discoveryChart()"),/1 opportunità trovate nelle ultime 24 ore/);
});
test("growth shows unmeasured areas without a level and says when history is short",()=>{
 const run=dashboard({opportunities:[{status:"discovered",count:4}]});
 assert.match(run("growthPage()"),/Lettura dello storico in corso/);
 const row=(recent,completed,quality)=>({agent:"Ricercatore",recent,cycles:10,completed,asked:20,answered:18,leads:0,quality});
 const growth=JSON.stringify({asOf:at(0),days:14,unit:"hour",first:at(600),middle:at(300),series:[{bucket:"2026-12-23T12",cycles:10,completed:5,asked:20,answered:18,quality:.3},{bucket:"2026-12-23T21",cycles:10,completed:10,asked:20,answered:18,quality:.1}],agents:[row(0,5,.3),row(1,10,.1)],usage:[{day:"2026-12-23",ok:2,failed:9}],tasks:null});
 const areas=Object.fromEntries(run("(g="+growth+",growthAreas())").map(a=>[a.name,a]));
 assert.equal(areas.Ricerche.change,50);
 assert.ok(areas["Qualità prove"].change<0);
 assert.equal(areas.Memoria.value,null);
 assert.equal(areas.Competenze.value,null);
 assert.equal(areas["Team IA"].value,null);
 assert.equal(areas.Incassi,undefined);
 assert.equal(areas.Lavoro,undefined);
 const page=run("growthPage()");
 assert.match(page,/Storico troppo breve/);
 assert.ok(!/undefined|NaN/.test(page));
});
test("eligibility panel separates agent work, human work and rejections",()=>{
 assert.match(dashboard({})("reviewPanel()"),/In attesa del primo controllo/);
 const row=(verdict,reasons)=>({title:"Lavoro",source_url:"https://example.com/",verdict,reasons,reward_minor:66000,currency:"USD",currency_decimals:2,checked_at:now});
 const html=dashboard({reviews:{available:true,counts:[{verdict:"eligible",reasons:["all_checks_passed"],count:7},{verdict:"rejected",reasons:["mirror"],count:11}],filtered:{too_small:51,value_unknown:1,payment_unsure:4},rows:[row("eligible",["all_checks_passed"]),row("needs_human",["agents_not_authorized","outside_agent_skills"])]},minimums:{jobs:50,pools:5}})("reviewPanel()");
 assert.match(html,/Superano i filtri<\/small><b>2/);assert.match(html,/Sotto 50 €<\/small><b>51/);assert.match(html,/Pagamento non certo<\/small><b>5/);
 assert.match(html,/value="50" selected/);
 assert.match(html,/Non dice se accetta agenti IA<br>Fuori dalle capacità degli agenti/);
 assert.match(html,/Copia di un altro annuncio/);
 assert.ok(!/undefined|NaN/.test(html));
});
test("the task selector shows the active choice and the pools without calling them income",()=>{
 const runs=["Ricercatore","Analista"].map(agent=>({agent,status:"research_complete",started_at:at(3),finished_at:at(2),s:{focus:"pools"}}));
 const run=dashboard({runs,focus:{focus:"pools",updatedAt:null},pools:{available:true,counts:[{verdict:"candidate",reasons:["address_only_stated"],count:1},{verdict:"candidate",reasons:["address_only_stated","low_value"],count:7},{verdict:"rejected",reasons:["testnet"],count:4}],
  rows:[{url:"https://faucet.example.org/",title:"<b>Pool</b>",verdict:"candidate",reasons:["address_only_stated"],checked_by:"Test & Earn",checked_at:now,network:"evm",receivable:true,amount:"20 USDC",value_eur:18.7},{url:"https://small.example.org/",title:"Piccola",verdict:"candidate",reasons:["address_only_stated","low_value"],amount:"0.1 DOGE",value_eur:.005,network:"dogecoin",receivable:true,checked_by:"x",checked_at:now},{url:"https://nano.example.org/",title:"N",verdict:"needs_human",reasons:["human_check"],network:"nano",receivable:false,value_eur:9,checked_by:"x",checked_at:now}]}});
 const view=run("focusPanel()");
 assert.equal(view.match(/aria-checked="true"/g).length,1);
 assert.match(view,/data-focus="pools" aria-checked="true"/);
 assert.match(view,/Vale dal prossimo ciclo/);
 assert.match(run("poolPanel()"),/&#60;b&#62;Pool/);
 assert.match(run("poolPanel()"),/non un incasso/);
 assert.match(run("poolPanel()"),/circa 18,70/);assert.match(run("poolPanel()"),/adesso sono 7\./);assert.ok(!/Piccola/.test(run("poolPanel()")),"small pools are left to the agents");
 assert.match(run("poolPanel()"),/Importo non dichiarato/);
 assert.match(run("poolPanel()"),/non hai un wallet per Nano/);
 assert.equal(run("poolPanel()").match(/data-choice="done"/g).length,2);
 const chosen=dashboard({pools:{available:true,counts:[],rows:[],choices:[{url:"https://x.org/",title:"X",choice:"done",choice_at:now}],lessons:{sites:["<i>.org"],networks:["nano"],done:[1],discarded:[]}}})("poolPanel()");
 assert.match(chosen,/Eseguite da te: 1/);assert.match(chosen,/&#60;i&#62;\.org/);assert.match(chosen,/Rimetti in elenco/);
 assert.match(dashboard({})("focusPanel()"),/non disponibile/);
});
test("what only Mirko can do is gathered in one place, without rows they cannot receive",()=>{
 const pool=(url,network,receivable,reasons=["human_check"])=>({url,title:url,verdict:"needs_human",reasons,checked_by:"Test & Earn",checked_at:now,network,receivable,value_eur:10});
 const run=dashboard({addresses:{evm:"0x"+"a".repeat(40)},pools:{available:true,counts:[],choices:[],rows:[pool("https://a.org/","evm",true),pool("https://b.org/","nano",false),pool("https://c.org/","evm",true,["agent_registration"])]},
  reviews:{available:true,counts:[],discarded:[{id:"github-issue:2",title:"Vecchia",source_url:"https://github.com/o/r/issues/2"}],rows:[{id:"github-issue:1",title:"<i>Lavoro</i>",source_url:"https://github.com/o/r/issues/1",verdict:"needs_human",reasons:["agents_not_authorized"],reward_minor:66000,currency:"USD",currency_decimals:2,checked_at:now}]}});
 assert.equal(run("todoCount()"),2);
 const html=run("todoPanel()");
 assert.match(html,/data-copy="evm"/);assert.match(html,/data-opportunity="github-issue:1" data-choice="discarded"/);
 assert.match(html,/&#60;i&#62;Lavoro/);assert.ok(!/b\.org|c\.org|undefined|NaN/.test(html));
 assert.match(run("reviewPanel()"),/Scartate da te: 1/);
 assert.match(dashboard({})("todoPanel()"),/Niente da fare per te adesso/);
});
test("ready answers replace the generic halt and the cadence follows the task",()=>{
 const data={opportunities:[{status:"eligible",count:2}],orders:{available:true,mode:"off",counts:[{status:"ready",count:2}],rows:[]}};
 assert.ok(dashboard(data)("blockers()").some(b=>b.name==="2 risposte pronte, nessuna consegnata"));
 assert.equal(dashboard({focus:{focus:"all"}})("cadence()"),"Tre sessioni ogni 5 minuti");
 assert.equal(dashboard({focus:{focus:"paid_work"}})("cadence()"),"Un agente ogni 5 minuti");
});
test("the clock joins the cycles of the same quarter of an hour",()=>{
 const history=[1,2,3].map(m=>({agent:"Ricercatore",status:m===2?"failed":"research_complete",started_at:at(m),finished_at:at(m)}));
 const html=dashboard({history})("cycleClock()");
 assert.equal(html.match(/data-tip/g).length,1);assert.match(html,/3 cicli, 1 con errore/);
});
test("every cycle takes the name of the craft it studied, and the AI monitor is on the first page",()=>{
 const run=dashboard({infrastructure:{ready:1,providers:[{provider:"groq",enabled:1,ready:true,ok:5,failed:1},{provider:"kilo",enabled:0,ready:false,ok:0,failed:0}]}});
 assert.deepEqual(run("[named('Crypto Work','Montatore'),named('Survey Agent'),named('Technology Scout'),seat('Test & Earn')]"),["Montatore","Archivio lavori","Cercatore di nuove IA","Postazione 4"]);
 assert.match(run("watchPanel()"),/1 su 2[^]*groq[^]*5 ok · 1 errori/);assert.ok(!/kilo/.test(run("watchPanel()")));
});
