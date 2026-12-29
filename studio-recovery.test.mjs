import test from "node:test";
import assert from "node:assert/strict";
import {make} from "./src/studio.mjs";
import {inventory} from "./manager/accounting.mjs";
import {reserveProvider} from "./manager/provider-quota.mjs";
import {DatabaseSync} from "node:sqlite";

test("Studio splits oversized short boards down to one line and preserves independent review",async()=>{
 const input={copione:{titolo:"x",battute:[{testo:"Uno"},{testo:"Due"}]}};
 let rejected=false,overview=0,lines=[];
 const desk={room:()=>true,elapsed:()=>0,sizeRejected:()=>rejected,
 async ask(role,instruction,data,parse,opts){
  rejected=false;
  if(role==="controllore"){
   assert.ok(opts.avoid.includes("writer"));
   if(data.lavoro||data.sequenza&&++overview===1){rejected=true;return null}
   return {engine:"critic",value:{mark:9,defects:[]}};
  }
  if(data.righe_da_disegnare?.length!==1){rejected=true;return null}
  const row=data.righe_da_disegnare[0];lines.push(row.riga);
  return {engine:"writer",value:parse(JSON.stringify({scene:[{riga_copiata:row.copia,inquadratura:"wide shot",chi:[],disegno:"test",moto:"run"}]}))};
 }};
 const result=await make(desk,{},"disegnatore",input,{brief:{parse:JSON.parse,check:()=>[]}});
 assert.deepEqual(lines,[1,2]);assert.equal(overview,2);assert.equal(result.best.mark,9);
});
test("Missing quota tables still fail closed",async()=>{
 await assert.rejects(inventory({prepare(){throw Error("no such table: ai_provider_limits")}}),/ai_provider_limits/);
});
test("Missing metadata leaves core reservations usable, never skips cooldown or daily limits",async()=>{
 const sql=new DatabaseSync(":memory:");
 sql.exec(`
 CREATE TABLE ai_infrastructure(provider,priority,infrastructure_type,enabled,status,zero_cost_verified,successful_calls,failed_calls,last_check_at,last_error);
 CREATE TABLE ai_provider_limits(provider,daily_limit,minute_limit,reviewed,evidence_ref,reviewed_at);
 CREATE TABLE provider_quota(provider,day,used,minute,minute_used,PRIMARY KEY(provider,day));
 CREATE TABLE ai_provider_backoff(provider,cooldown_until,reason);
 CREATE TABLE ai_daily_usage(provider,day,ok,failed,tokens,neurons,measured);
 CREATE TABLE ai_daily_costs(provider,day,amount_micros,currency);
 CREATE TABLE ai_quota_observations(provider,status,checked_at,used,daily_limit,remaining);
 CREATE TABLE ai_observation_base(provider,checked_at,local_used);
 INSERT INTO ai_infrastructure VALUES('requesty',1,'text',1,'ready',1,1,0,NULL,NULL);
 INSERT INTO ai_provider_limits VALUES('requesty',1,1,1,'verified','today');
 `);
 const DB={prepare(q){return {bind(...args){const st=sql.prepare(q);return {first:()=>st.get(...args),all:()=>({results:st.all(...args)}),run:()=>({meta:st.run(...args)})}}}}};
 const now=1700000000000,env={DB,AION_D1_ROUTING:"yes"};
 const [p]=await inventory(DB,now);
 assert.equal(p.eligible,true);assert.equal(p.diagnostic_status,null);
 sql.exec("INSERT INTO ai_provider_backoff VALUES('requesty',1700000010000,'wait')");
 assert.equal(await reserveProvider(env,"requesty",now),false);
 assert.equal(await reserveProvider(env,"requesty",now+20000),true);
 assert.equal(await reserveProvider(env,"requesty",now+90000),false);
 sql.close();
});

import {spareCreativeDue,spareCreativeEpisode} from "./src/studio-focus.mjs";
test("A stalled delivery can wake an existing short, never a new project or a locked turn",async()=>{
 const sql=new DatabaseSync(":memory:");
 sql.exec(`CREATE TABLE studio_stories(id,kind,stage);
 CREATE TABLE studio_episodes(id,body,stage,next_at);
 INSERT INTO studio_stories VALUES(5,'short','active');
 INSERT INTO studio_episodes VALUES(14,'{"storia":5}','board',50);`);
 const db={prepare:q=>({bind:(...args)=>({first:()=>sql.prepare(q).get(...args)})})};
 const project={episode:-2,stage:"ready",busy_until:0,release_state:"loading",release_updated:0};
 assert.equal(await spareCreativeDue(db,project,40),false);
 assert.equal(await spareCreativeDue(db,{...project,busy_until:70},60),false);
 assert.equal(await spareCreativeDue(db,project,60),false);
 assert.equal(await spareCreativeDue(db,project,900000),true);
 assert.equal(spareCreativeEpisode([{id:14,body:{storia:5},stage:"board",next_at:50}],[{id:5,kind:"short"}],project,900000).id,14);
 sql.close();
});
