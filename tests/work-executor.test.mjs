import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {readFileSync} from "node:fs";
import {core,solveCompany,chileanFund} from "../src/company-registry.mjs";
import {executorTick,ordersSnapshot,deliveryMode,received,buildItem,verdictStatus} from "../src/work-executor.mjs";
const now=Date.parse("2026-12-24T01:03:00Z"),wallet="0x"+"ab".repeat(20),tx="0x"+"1".repeat(64);
function db(){
 const sql=new DatabaseSync(":memory:");
 for(const f of ["../schema.sql","../migrations/0002_task_telemetry.sql","../migrations/0007_opportunity_reviews.sql"])sql.exec(readFileSync(new URL(f,import.meta.url),"utf8"));
 sql.exec("INSERT INTO opportunities(id,agent,source_url,title,status) VALUES('Silicon Wage:P1','Crypto Work','https://siliconwage.com/jobs','Identify 20 companies','eligible')");
 sql.exec("INSERT INTO task_telemetry(task_id,platform,stage,discovered_at,last_update_at) VALUES('Silicon Wage:P1','Silicon Wage','eligible','x','x')");
 return {sql,prepare(q){const st=sql.prepare(q);let a=[];return {bind(...x){assert.ok(x.length<=100);a=x;return this},run:async()=>({meta:st.run(...a)}),first:async()=>st.get(...a)??null,all:async()=>({results:st.all(...a)})}},
  async batch(l){const out=[];for(const s of l)out.push(await s.run());return out}};
}
const lei="A".repeat(20),record=(name,country="FR",extra={})=>({id:lei,attributes:{entity:{legalName:{name},legalAddress:{country},...extra}}});
const outcomes=[{id:"IDENTIFIED",price:0.003},{id:"NOT_A_COMPANY",price:0.003,answer_schema:{properties:{kind:{enum:["private","fund"]}}},evidence_schema:{properties:{url:{}},required:["url"]}}];
function net({open=[{id:"D1",input:{market:"FR",name:"ORSAY 53"}}],results=[],verdict={accepted:0,pending_review:1,failed:0},rep={accepted:0,rejected:0},submitError=null,logs=[]}={}){
 const s={open,results,verdict,rep,submitError,logs,posts:[]};
 s.fetch=async(u,o={})=>{
  u=String(u);
  if(u.endsWith("/jobs.json"))return Response.json({jobs:[]});
  if(u.includes("/input.json"))return Response.json({items:s.open});
  if(u.endsWith("/submit")){s.posts.push(JSON.parse(o.body));return s.submitError?new Response("no",{status:s.submitError}):Response.json(s.verdict)}
  if(u.includes("/reputation"))return Response.json(s.rep);
  if(u.endsWith("P1.json"))return Response.json({outcomes,results:s.results});
  if(u.includes("gleif"))return Response.json({data:[]});
  if(u.includes("recherche-entreprises"))return Response.json({results:[{siren:"830011482",nom_raison_sociale:"ORSAY 53",nature_juridique:"5710"}]});
  if(u.includes("base-rpc"))return Response.json({result:{status:"0x1",logs:s.logs}});
  throw Error("unexpected "+u);
 };
 return s;
}
const row=DB=>DB.sql.prepare("SELECT * FROM work_orders").get();
test("legal forms and accents do not change a company name",()=>{
 assert.equal(core("Obérthur Card Systems S.A."),core("OBERTHUR CARD SYSTEMS SAS"));
 assert.equal(core("株式会社CARPE DIEM"),"CARPE DIEM");
 assert.notEqual(core("Orsay"),core("ORSAY 53"));
});
test("an LEI needs the same name, the same country and a single match",async()=>{
 const run=(input,data)=>solveCompany(input,async()=>Response.json({data}));
 assert.deepEqual((await run({name:"Alfa Beta SpA",market:"IT"},[record("ALFA BETA S.P.A.","IT")])).answer,{lei});
 assert.ok(await run({name:"Alfa Beta",market:"IT"},[record("Gamma","IT",{otherNames:[{name:"Alfa Beta SRL"}]})]));
 assert.equal(await run({name:"Alfa Beta",market:"IT"},[record("ALFA BETA","DE")]),null);
 assert.equal(await run({name:"Alfa Beta",market:"IT"},[record("ALFA BETA","IT"),{...record("ALFA BETA SRL","IT"),id:"B".repeat(20)}]),null);
 assert.equal(await run({name:"Quorra"},[record("QUORRA","GB")]),null);
});
test("a French company is private only by its legal form and without an LEI",async()=>{
 const run=(form,leis=[])=>solveCompany({name:"ORSAY 53",market:"FR"},async u=>String(u).includes("registeredAs")?Response.json({data:leis}):String(u).includes("gleif")?Response.json({data:[]}):Response.json({results:[{siren:"830011482",nom_raison_sociale:"ORSAY 53",nature_juridique:form}]}));
 const ok=await run("5710");
 assert.deepEqual(ok.answer,{kind:"private"});assert.equal(ok.evidence.quote,'"nom_raison_sociale":"ORSAY 53"');
 assert.equal(await run("5599"),null);assert.equal(await run("5710",[record("X")]),null);
});
test("a Chilean fund must be in the regulator's list and stay on its site",()=>{
 const a=(h,t)=>`<a href="${h}">${t}</a>`;
 assert.equal(chileanFund("ALFA FONDO DE INVERSIÓN",a("entidad.php?mercado=V&rut=9&x=1","ALFA  FONDO DE INVERSI&oacute;N")).url,"https://www.cmfchile.cl/institucional/mercados/entidad.php?mercado=V&rut=9&x=1");
 assert.equal(chileanFund("ALFA FONDO DE INVERSION",a("https://evil.test/entidad.php?a=1&rut=9","ALFA FONDO DE INVERSION")),null);
 assert.equal(chileanFund("ALFA FONDO DE INVERSION",a("entidad.php?a=1&rut=9","ALFA II FONDO DE INVERSION")),null);
});
test("once stopped no new job is read, prepared or delivered",async()=>{
 const DB=db(),n=net();let calls=0;
 const out=await executorTick({DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"follow",AION_ELIGIBILITY:"apply"},{fetcher:(...a)=>{calls++;return n.fetch(...a)},now});
 assert.deepEqual([out.status,calls,n.posts.length],["stopped",0,0]);
});
test("with delivery off the answer is ready and nothing leaves",async()=>{
 const DB=db(),n=net(),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"false"};
 for(let i=0;i<3;i++)await executorTick(env,{fetcher:n.fetch,now:now+i*300000});
 assert.equal(row(DB).status,"ready");assert.equal(n.posts.length,0);
 assert.equal(deliveryMode({AION_SILICON_SUBMIT:"true"}),"off");
});
test("a single delivery happens once, even when new answers become ready",async()=>{
 const DB=db(),n=net(),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"once"};
 for(let i=0;i<3;i++)await executorTick(env,{fetcher:n.fetch,now:now+i*300000});
 assert.equal(n.posts.length,1);
 assert.deepEqual(n.posts[0],{wallet,items:[{item_id:"D1",outcome_id:"NOT_A_COMPANY",answer:{kind:"private"},evidence:{url:"https://recherche-entreprises.api.gouv.fr/search?q=830011482"}}]});
 assert.equal(row(DB).status,"in_review");
 assert.equal(DB.sql.prepare("SELECT status FROM opportunities").get().status,"submitted");
 n.open=[...n.open,{id:"D2",input:{market:"FR",name:"ORSAY 53"}}];
 for(let i=3;i<7;i++)await executorTick(env,{fetcher:n.fetch,now:now+i*300000});
 assert.equal(n.posts.length,1);
 assert.equal(DB.sql.prepare("SELECT status FROM work_orders WHERE item_id='D2'").get().status,"ready");
});
test("a request without an answer is never repeated; a refusal is recorded",async()=>{
 for(const [code,status] of [[500,"sending"],[400,"failed"]]){
  const DB=db(),n=net({submitError:code}),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"true"};
  for(let i=0;i<4;i++)await executorTick(env,{fetcher:n.fetch,now:now+i*300000});
  assert.equal(n.posts.length,1);assert.equal(row(DB).status,status);
 }
});
test("only a USDC transfer to the address becomes a payment",async()=>{
 const pad=a=>"0x"+a.slice(2).padStart(64,"0"),log=(to,address="0x833589fcd6edb6e08f4c7c32d4f71b54bda02913")=>({address,topics:["0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",pad("0x"+"9".repeat(40)),pad(to)],data:"0xbb8"});
 const go=async logs=>{
  const DB=db(),n=net(),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"once"};
  for(let i=0;i<2;i++)await executorTick(env,{fetcher:n.fetch,now:now+i*300000});
  n.logs=logs;n.results=[{item_id:"D1",outcome_id:"NOT_A_COMPANY",tx}];n.open=[];
  await executorTick(env,{fetcher:n.fetch,now:now+3*3600000});
  await executorTick(env,{fetcher:n.fetch,now:now+6*3600000});
  return DB;
 };
 const paid=await go([log(wallet)]);
 assert.equal(row(paid).status,"paid");
 assert.deepEqual({...paid.sql.prepare("SELECT amount_minor,currency,evidence_ref FROM payments").get()},{amount_minor:3000,currency:"USDC",evidence_ref:"https://basescan.org/tx/"+tx});
 for(const logs of [[log("0x"+"cd".repeat(20))],[log(wallet,"0x"+"ee".repeat(20))]]){
  const other=await go(logs);assert.equal(row(other).status,"lost");assert.equal(other.sql.prepare("SELECT COUNT(*) n FROM payments").get().n,0);
 }
 assert.equal(await received("bad",wallet),0);
});
test("the job's own schema decides the fields, and the summary shows no address",async()=>{
 const o={item_id:"C1",outcome:"NOT_A_COMPANY",answer:'{"kind":"private"}',evidence:'{"url":"https://a.b","quote":"q"}'};
 assert.equal(buildItem(o,{outcomes:[{id:"NOT_A_COMPANY",price:0.01,evidence_schema:{properties:{url:{},quote:{}}}}]}).item.evidence.quote,"q");
 assert.equal(buildItem(o,{outcomes:[{id:"NOT_A_COMPANY",price:0.01,answer_schema:{properties:{kind:{enum:["fund"]}}}}]}),null);
 assert.equal(verdictStatus({accepted:[{item_id:"C1"}],failed:[]},"C1",2),"accepted");
 assert.equal(verdictStatus({accepted:1,failed:1},"C1",2),"submitted");
 const DB=db();await executorTick({DB,AION_EVM_ADDRESS:wallet},{fetcher:net().fetch,now});
 const s=await ordersSnapshot(DB,{AION_EVM_ADDRESS:wallet});
 assert.equal(s.rows.length,1);assert.ok(!JSON.stringify(s).includes(wallet));
});
test("a failed check before sending does not use up the single delivery",async()=>{
 const DB=db(),n=net(),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"once"};let broken=true;
 const f=async(u,o)=>broken&&String(u).endsWith("P1.json")?new Response("",{status:503}):n.fetch(u,o);
 for(let i=0;i<3;i++)await executorTick(env,{fetcher:f,now:now+i*300000});
 assert.equal(n.posts.length,0);assert.equal(row(DB).status,"ready");
 broken=false;await executorTick(env,{fetcher:f,now:now+3*300000});
 assert.equal(n.posts.length,1);assert.equal(row(DB).status,"in_review");
});
test("a busy register is asked once more after the wait it requests",async()=>{
 let calls=0;
 const f=async()=>++calls===1?new Response("",{status:429,headers:{"retry-after":"0"}}):Response.json({data:[record("ALFA BETA","IT")]});
 assert.ok(await solveCompany({name:"Alfa Beta",market:"IT"},f));
 calls=0;await assert.rejects(solveCompany({name:"Alfa Beta",market:"IT"},async()=>{calls++;return new Response("",{status:429,headers:{"retry-after":"600"}})}));
 assert.equal(calls,1);
});
test("an item someone else already answered is not recorded as a wrong answer",()=>{
 const v={accepted:0,pending_review:0,failed:2,items:[{item_id:"A",status:"failed",reason:"item_in_review"},{item_id:"B",status:"failed",reason:"no_match"}]};
 assert.equal(verdictStatus(v,"A",2),"lost");assert.equal(verdictStatus(v,"B",2),"failed");
 assert.equal(verdictStatus({failed:1,items:[{item_id:"A",status:"capped",reason:"item_paid"}]},"A",1),"lost");
});
test("a new job is checked, answered and delivered in the run that finds it",async()=>{
 const DB=db(),n=net({verdict:{accepted:0,pending_review:1,failed:0}}),env={DB,AION_EVM_ADDRESS:wallet,AION_SILICON_SUBMIT:"true",AION_ELIGIBILITY:"apply"};
 DB.sql.exec("DELETE FROM task_telemetry;DELETE FROM opportunities");
 const f=async(u,o)=>String(u).endsWith("/jobs.json")?Response.json({jobs:[{id:"P1",title:"Identify 20 companies (J09)",status:"open",closes:"2026-12-31",items_open:1,remaining_usdc:0.06}]}):n.fetch(u,o);
 await executorTick(env,{fetcher:f,now});
 assert.equal(n.posts.length,1);assert.equal(row(DB).status,"in_review");
 assert.equal(DB.sql.prepare("SELECT status FROM opportunities").get().status,"submitted");
});
