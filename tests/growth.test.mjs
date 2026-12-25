import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import fs from "node:fs";
import worker from "../src/worker.mjs";
import {growthSnapshot} from "../src/growth.mjs";
const now=Date.parse("2026-12-23T12:00:00Z");
function fixture(){
 const sql=new DatabaseSync(":memory:");
 sql.exec(fs.readFileSync(new URL("../schema.sql",import.meta.url),"utf8"));
 const DB={prepare(q){const stmt=sql.prepare(q);let p=[];return {bind(...a){p=a;return this},first:async()=>stmt.get(...p),all:async()=>({results:stmt.all(...p).map(r=>({...r}))})}}};
 let id=0;
 const run=(hours,status,summary,agent="Crypto Work")=>sql.prepare("INSERT INTO agent_runs VALUES(?,?,?,?,?,?)").run("r"+id++,agent,new Date(now-hours*3600000).toISOString(),null,status,typeof summary==="string"?summary:JSON.stringify(summary));
 return {sql,DB,run};
}
const source=(ok,extra={})=>({source:"github",ok,...extra});
const learning=quality=>({learning:{feedback:{newLeads:1,sources:[{source:"github",ok:true,quality},{source:"gdelt",ok:false,quality:0}]}}});
test("growth compares measured halves, ignores running cycles and broken summaries",async()=>{
 const {DB,run}=fixture();
 run(10,"failed","{broken");
 run(9,"research_complete",{sources:[source(true),source(false)]});
 run(1,"research_complete",{sources:[source(true),source(false,{skipped:true})],optional:learning(.4)});
 run(1,"research_complete",{study:{craft:"Montatore"}});
 run(.5,"running",{sources:[source(true)]});
 run(1,"research_complete",{sources:[source(true)]},"AION Manager");
 const g=await growthSnapshot(DB,now);
 assert.equal(g.unit,"hour");
 assert.deepEqual(g.agents.map(r=>[r.agent,r.recent,r.cycles,r.completed,r.asked,r.answered,r.leads,r.quality]),[["Archivio lavori",0,2,1,2,1,0,null],["Archivio lavori",1,1,1,1,1,1,.4],["Montatore",1,1,1,0,0,0,null]]);
 assert.equal(g.series.length,3);
 assert.equal(g.tasks,null);assert.equal(g.usage,null);
});
test("longer history is grouped by day and old cycles are left out",async()=>{
 const {DB,run}=fixture();
 for(const day of [30,5,4,1])run(day*24,"research_complete",{sources:[source(true)]});
 const g=await growthSnapshot(DB,now);
 assert.equal(g.unit,"day");
 assert.deepEqual(g.series.map(r=>r.bucket),["2026-12-18","2026-12-19","2026-12-22"]);
 assert.deepEqual((await growthSnapshot(fixture().DB,now)).series,[]);
});
test("growth endpoint needs the view token and returns aggregates only",async()=>{
 const {DB,run}=fixture();run(1,"research_complete",{sources:[source(true)],targetedQuery:"private query"});
 const env={DB,AION_VIEW_TOKEN:"t"},call=headers=>worker.fetch(new Request("https://example.org/api/growth",{headers}),env,{waitUntil(){}});
 assert.equal((await call({})).status,401);
 const r=await call({Authorization:"Bearer t"});
 assert.equal(r.status,200);assert.ok(!(await r.text()).includes("private query"));
});
