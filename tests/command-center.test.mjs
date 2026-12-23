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
  runs:[{agent:"Crypto Work",status:"research_complete",started_at:at(3),finished_at:at(2),s:{}}],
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
 const rows=dashboard({infrastructure:null,runs:[{agent:"Crypto Work",status:"research_complete",started_at:at(60),finished_at:at(59),s:{}}]})("blockers()");
 assert.ok(rows.some(b=>b.name==="Gli agenti non partono"));
 assert.ok(rows.some(b=>b.level==="unknown"));
});
test("charts draw registry rows only and stay empty without data",()=>{
 const empty=dashboard({});
 for(const chart of ["cycleClock()","discoveryChart()","graph()","sourceHeat()"])assert.match(empty(chart),/class="empty"/,chart);
 assert.match(empty("gauges()"),/Nessun motore ha una quota misurata/);
 assert.match(dashboard({infrastructure:null})("engineComb()"),/non disponibile/);
 const history=[{agent:"Crypto Work",status:"research_complete",started_at:at(3),finished_at:at(2)},{agent:"Survey Agent",status:"failed",started_at:at(8),finished_at:at(7)}];
 const recent=[{agent:"Crypto Work",status:"discovered",created_at:"2026-12-23 21:30:00"},{agent:"Crypto Work",status:"discovered",created_at:"2026-12-20 21:30:00"}];
 const run=dashboard({history,recent});
 assert.equal(run("cycleClock()").match(/data-tip/g).length,2);
 assert.match(run("discoveryChart()"),/1 opportunità trovate nelle ultime 24 ore/);
});
