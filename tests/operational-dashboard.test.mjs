import test from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
const html=readFileSync(new URL("../public/index.html",import.meta.url),"utf8");
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
test("dashboard's inline script parses and defaults to the operational center",()=>{
 assert.doesNotThrow(()=>new vm.Script(script));
 assert.match(script,/let page='control'/);
 assert.match(script,/page=Object\.hasOwn\(pages,k\)\?k:'control'/);
});
const source=script.slice(script.indexOf("const foldPanel="),script.indexOf("async function chooseStudioMode("));
const panel=(title,body,act="")=>"<h2>"+title+"</h2>"+body+act;
const stub={
 E:v=>String(v??"").replaceAll("<","&lt;"),panel,empty:t=>t,table:(h,rows,none)=>rows.length?rows.flat().join(" | "):none,
 fmt:v=>String(v??"—"),link:()=>"",sign:(a,b,c)=>[a,b,c].join(" "),signs:panel,roleName:x=>x||"—",jobOwner:{board:"disegnatore"},stageNames:{board:"Scene",idea:"Idea"},studioErrors:{},paused:()=>false,studioFresh:true,
 st:{available:true,control:{mode:"production"},project_focus:{episode:3,story:2,stage:"board"},doing:{role:"disegnatore"},last_studio_activity:100,episodes:[{id:1,title:"OLD_STOPPED",stage:"stopped"},{id:2,title:"OLD_READY",stage:"ready"},{id:3,title:"NEW_SHORT",story:2,stage:"board",script:[1,2,3,4,5],production_plan:{profile:"short-vertical-v1",duration:{min:15,max:20},scenes:[5,6]},checks:{idea:{voto:8}}}],stories:[{id:1,stage:"stopped",idea:"OLD_STORY"},{id:2,kind:"short",stage:"active",made:1,total:1}]},
 d:{focus:{focus:"all"},infrastructure:{providers:[]}},choosing:false,modeSaving:false,studioModes:[["production","Solo produzione","Un lavoro alla volta"]],blockersPanel:()=>"BLOCKERS",workshopPanel:active=>active?"ACTIVE_WORKSHOP":"ALL_WORKSHOP",servicesPanel:()=>"MEDIA_DETAILS",operationalAgents:()=>"OPERATIONS",enginePanel:()=>"ENGINE_DETAILS",guardPanel:()=>"COST_GUARD",releasePanel:()=>"RELEASE_APPROVAL",
 answers:()=>({ok:10,ko:2}),awake:()=>3,count:x=>x,engineName:x=>x,guard:null,percent:x=>x+"%"
};
function ctx(){let c=vm.createContext({...stub});vm.runInContext(source,c);return c}
test("operational queue shows active work only and renders the real short profile",()=>{
 const c=ctx(),q=vm.runInContext("activeQueuePanel()",c),p=vm.runInContext("activeProjectPanel()",c);
 assert.match(q,/NEW_SHORT/);assert.doesNotMatch(q,/OLD_STOPPED|OLD_READY|OLD_STORY/);
 assert.match(p,/15–20 secondi/);assert.match(p,/disegnatore/);
});
test("control retains protections, publishing and active workshop, not obsolete research widgets",()=>{
 const out=vm.runInContext("controlPage()",ctx());
 for(const key of ["ACTIVE_WORKSHOP","COST_GUARD","RELEASE_APPROVAL","Comandi","IA operative","Coda produttiva"])assert.ok(out.includes(key),key);
 assert.doesNotMatch(out,/ALL_WORKSHOP|Orologio dei cerchi|Riepilogo agenti|Lavori autonomi/);
 assert.match(out,/operational-engines/);
});
test("control no longer polls unrelated historical modules",()=>{
 assert.match(script,/if\(!d\|\|page!=='growth'\|\|/);
 assert.match(script,/if\(!d\|\|page!=='roadmap'\|\|/);
 assert.match(script,/if\(!d\|\|page!=='channels'\|\|/);
});
