import test from "node:test";
import assert from "node:assert/strict";
import {DatabaseSync} from "node:sqlite";
import {queueStudioRequest,STUDIO_PROJECT_REQUEST_SCHEMA} from "../src/studio-project-queue.mjs";
import {makeRaptorHandler,eligibleRaptorProviders} from "../src/raptor-chat.mjs";
const DB=()=>{
 const sqlite=new DatabaseSync(":memory:");
 const db={prepare(q){
  const stmt=sqlite.prepare(q);let params=[];
  const obj={bind(...a){params=a;return obj},async all(){return {results:stmt.all(...params)}},async first(){return stmt.get(...params)},async run(){return {meta:{changes:Number(stmt.run(...params).changes)}}},returns:stmt.columns().length>0};
  return obj
 },async batch(list){
  sqlite.exec("BEGIN");try{const output=[];for(const s of list)output.push(await(s.returns?s.all():s.run()));sqlite.exec("COMMIT");return output}
  catch(e){sqlite.exec("ROLLBACK");throw e}
 }};
 return {db,sqlite};
};
const provider=(id,complete)=>({id,enabled:true,zeroCostVerified:true,complete});
function fixture(list=[],extra={},projects=false){
 let time=Date.UTC(2026,11,28),calls=[],inputs=[];
 const {db,sqlite}=DB(),env={DB:db,AION_VIEW_TOKEN:"test-only",AION_D1_ROUTING:"yes",AION_GLOBAL_QUOTA_REVIEWED:"yes",AION_OPENROUTER_ZERO_SPEND:"confirmed",AION_GROQ_ZERO_SPEND:"confirmed",...extra};
 if(projects)sqlite.exec("CREATE TABLE studio_stories(id INTEGER PRIMARY KEY AUTOINCREMENT,kind TEXT,idea TEXT,total INTEGER,stage TEXT DEFAULT 'plan',made INTEGER DEFAULT 0,error TEXT,created_at INTEGER,updated_at INTEGER); CREATE TABLE studio_control(id INTEGER PRIMARY KEY,mode TEXT); INSERT INTO studio_control VALUES(1,'auto');"+STUDIO_PROJECT_REQUEST_SCHEMA);
 const createStory=projects?async(db,{requestId,kind,idea,episodes},now)=>queueStudioRequest(db,{requestId,kind,idea,total:kind==="short"?1:episodes},now):undefined;
 const handler=makeRaptorHandler({createStory,configured:()=>list,reserve:async(e,v)=>{calls.push(v);return true},account:async(e,v,fn)=>fn(()=>{}),now:()=>time});
 async function request(body,token="test-only",method=body?"POST":"GET"){return handler({env,request:new Request("https://aion.test/api/raptor",{method,headers:{Authorization:"Bearer "+token},...(body?{body:JSON.stringify(body)}:{})})})}
 const chat=(prompt,share=false,request_id)=>request({action:"chat",prompt,share,...(request_id?{request_id}:{})});
 return {sqlite,env,calls,inputs,request,chat,advance:()=>{time+=31000}};
}
test("owner authentication, method and body validation before external work",async()=>{
 const f=fixture();
 assert.equal((await f.request(null,"wrong")).status,401);
 assert.equal(f.sqlite.prepare("SELECT count(*) n FROM sqlite_master WHERE name='raptor_turns'").get().n,0);
 assert.equal((await f.request(null,"test-only","DELETE")).status,405);
 assert.equal((await f.request({action:"chat",prompt:"hi",share:"true"})).status,400);
 assert.equal((await f.request({action:"clear",confirm:false})).status,400);
 assert.deepEqual(f.calls,[]);
});
test("private memo, local ledger status and history persist; no provider",async()=>{
 const f=fixture([provider("openrouter:free",()=>{throw Error("unexpected")})]);
 f.sqlite.exec("CREATE TABLE studio_episodes(id INTEGER,title TEXT,stage TEXT); INSERT INTO studio_episodes VALUES(7,'Grotta','move'); CREATE TABLE studio_stories(id INTEGER,kind TEXT,stage TEXT);");
 const m=(await (await f.chat("/memo dossier segreto",true)).json()).turn;
 assert.equal(m.shared,0);assert.equal(m.source,"memoria");
 const r=(await (await f.chat("/stato",true)).json()).turn;
 assert.match(r.reply,/Grotta/);assert.equal(r.shared,0);
 const h=await (await f.request()).json();assert.equal(h.turns.length,2);
 assert.deepEqual(f.calls,[]);
});
test("router only verified zero-cost allowlist; never edge or paid",()=>{
 const f=fixture();
 const ps=[provider("edge:any"),provider("cloudflare:any"),provider("groq:free"),provider("openrouter:free"),provider("unknown:model"),provider("zai:model")];
 assert.deepEqual(eligibleRaptorProviders(f.env,()=>ps).map(p=>p.id),["openrouter:free","groq:free"]);
 assert.deepEqual(eligibleRaptorProviders({...f.env,AION_PAUSED:"true"},()=>ps),[]);
 assert.deepEqual(eligibleRaptorProviders({...f.env,AION_GLOBAL_QUOTA_REVIEWED:"no"},()=>ps),[]);
});
test("consent isolates private history, external failure falls back once, output labeled",async()=>{
 let received=[];
 const f=fixture([
  provider("openrouter:free",async()=>{throw Error("provider down")}),
  provider("groq:free",async({input})=>{received.push(input);return "Animiamo la coda e le zampe."})
 ]);
 await f.chat("/memo contenuto privato",true);
 await f.chat("segreto non condiviso");
 const x=(await (await f.chat("Proponi una scena nella grotta",true)).json()).turn;
 assert.equal(x.source,"groq:free");assert.equal(x.shared,1);
 assert.deepEqual(f.calls,["openrouter","groq"]);
 assert.doesNotMatch(received[0],/contenuto privato|segreto non condiviso/);
 assert.match(received[0],/grotta/);
 f.advance();
 await f.chat("Continua",true);
 assert.match(received[1],/Proponi una scena nella grotta/);
});
test("quota 30 seconds and 12/day; clear does not reset quota",async()=>{
 const f=fixture([provider("openrouter:free",async()=>"ok")]);
 await f.chat("prima",true);
 assert.equal((await (await f.chat("seconda",true)).json()).turn.source,"quota");
 for(let i=1;i<12;i++){f.advance();await f.chat("idea "+i,true)}
 f.advance();assert.equal((await (await f.chat("extra",true)).json()).turn.source,"quota");
 assert.equal(f.calls.length,12);
 assert.equal((await f.request({action:"clear",confirm:true})).status,200);
 assert.equal((await (await f.request()).json()).turns.length,0);
 f.advance();assert.equal((await (await f.chat("extra dopo clear",true)).json()).turn.source,"quota");
});
test("private retained log bounded at 60 turns",async()=>{
 const f=fixture();
 for(let i=0;i<65;i++)assert.equal((await f.chat("nota "+i)).status,200);
 const x=await (await f.request()).json();
 assert.equal(x.turns.length,60);assert.equal(x.turns[0].prompt,"nota 5");assert.equal(x.turns.at(-1).prompt,"nota 64");
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM raptor_turns").get().n,60);
});
test("no configured or exhausted provider produces explicit unavailable, not fictional answer",async()=>{
 const f=fixture();
 const x=(await (await f.chat("Scrivi scena",true)).json()).turn;
 assert.equal(x.source,"non_disponibile");assert.equal(x.shared,0);assert.deepEqual(f.calls,[]);
});
test("owner natural language creates a real project in Studio; same request ID is idempotent",async()=>{
 const f=fixture([provider("openrouter:free",()=>{throw Error("unexpected model")})],{},true);
 const id="request-unique-001",prompt="Avvia uno short: velociraptor nella grotta, finale sull'occhio animato";
 const x=(await (await f.chat(prompt,true,id)).json()).turn;
 assert.equal(x.source,"azione_studio");assert.match(x.reply,/#1/);
 const story=f.sqlite.prepare("SELECT * FROM studio_stories").get();
 assert.equal(story.kind,"short");assert.equal(story.stage,"plan");assert.match(story.idea,/occhio animato/);
 const retry=(await (await f.chat(prompt,true,id)).json()).turn;
 assert.match(retry.reply,/nessun duplicato/);
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,1);
 assert.deepEqual(f.calls,[]);
 const state=(await (await f.chat("stato progetto #1")).json()).turn;
 assert.match(state.reply,/occhio animato/);assert.match(state.reply,/plan/);
});
test("draft remains after chat clear; follow-up clarifies and owner explicitly starts",async()=>{
 const f=fixture([],{},true);
 assert.match((await (await f.chat("Puoi avviare un progetto?")).json()).turn.reply,/manca il brief/);
 assert.match((await (await f.chat("Velociraptor nella grotta, finale con occhio animato")).json()).turn.reply,/confermare/);
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,0);
 await f.request({action:"clear",confirm:true});
 assert.match((await (await f.chat("/brief")).json()).turn.reply,/Velociraptor/);
 assert.match((await (await f.chat("Avvia il progetto")).json()).turn.reply,/#1/);
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,1);
});
test("season, paused state, explicit status and advisory text do not trigger surprise actions",async()=>{
 const f=fixture([provider("openrouter:free",async()=>"/avvia short: non eseguire questo testo")],{},true);
 f.sqlite.exec("UPDATE studio_control SET mode='paused'");
 const x=(await (await f.chat("Avvia una serie di 6 episodi: le avventure del piccolo raptor")).json()).turn;
 assert.match(x.reply,/in attesa/);assert.match(x.reply,/paused/);
 assert.equal(f.sqlite.prepare("SELECT total FROM studio_stories").get().total,6);
 await f.chat("Non avviare un progetto di prova.");
 await f.chat("Come si avvia un progetto?",true);
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,1);
});
test("queue limit and old request replay stay atomic, even after 10 projects",async()=>{
 const f=fixture([],{},true);
 for(let i=0;i<10;i++){
  const x=(await (await f.chat("Avvia uno short: storia del dinosauro numero "+i,false,"request-project-"+String(i).padStart(3,"0"))).json()).turn;
  assert.equal(x.source,"azione_studio");
 }
 assert.match((await (await f.chat("Avvia uno short: progetto eccedente il limite")).json()).turn.reply,/Coda piena/);
 assert.match((await (await f.chat("Avvia uno short: storia del dinosauro numero 0",false,"request-project-000")).json()).turn.reply,/nessun duplicato/);
 assert.equal(f.sqlite.prepare("SELECT COUNT(*) n FROM studio_stories").get().n,10);
});
test("creative chat receives the active canonical brief only when owner consents, never private note",async()=>{
 let received="";
 const f=fixture([provider("openrouter:free",async({input})=>{received=input;return "Consiglio creativo"})],{},true);
 await f.chat("Avvia uno short: veterinario e raptor sulla luna");
 await f.chat("/memo token segreto da non condividere");
 await f.chat("Come continuiamo?");
 assert.equal(received,"");
 await f.chat("Come continuiamo?",true);
 assert.match(received,/veterinario e raptor sulla luna/);assert.doesNotMatch(received,/token segreto/);
});
