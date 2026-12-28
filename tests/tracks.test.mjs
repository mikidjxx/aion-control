import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {database} from "./helpers/d1.mjs";
import {tracksRequest,TRACK_SCHEMA,MOST_WAITING} from "../src/tracks.mjs";
import {runnerRequest} from "../src/studio-runner.mjs";
import {STUDIO_SCHEMA} from "../src/studio.mjs";
import {ogg,base64} from "../public/musica/opus.mjs";
const now=Date.parse("2026-12-26T14:00:00Z");
function desk(){
 const env={DB:database(),AION_VIEW_TOKEN:"v",AION_STUDIO:"true"};
 const call=async(body,key="v",at=now)=>{const r=await tracksRequest({env,request:new Request("https://x/api/tracks",{method:body?"POST":"GET",headers:{Authorization:"Bearer "+key},...(body?{body:JSON.stringify(body)}:{})})},at);return {status:r.status,...await r.json()}};
 const offer=async(title="Notte",at=now)=>{const {id}=await call({title,bpm:104,seconds:75,parts:2},"v",at);await call({id,part:0,data:"AAAA"},"v",at);await call({id,part:1,data:"BBBB"},"v",at);return id};
 return {env,call,offer};
}
test("a track is offered in parts, listed when whole, and can be withdrawn",async()=>{
 const {call}=desk();
 assert.equal((await call(null,"no")).status,401);assert.deepEqual((await call()).tracks,[]);
 const {id}=await call({title:" Notte  di neon ",bpm:104,seconds:75,parts:2});
 await call({id,part:0,data:"AAAA"});assert.deepEqual((await call()).tracks,[]);
 assert.equal((await call({id,part:2,data:"AAAA"})).status,400);assert.equal((await call({id,part:1,data:"<b>"})).status,400);
 await call({id,part:1,data:"BB=="});const [t]=(await call()).tracks;assert.equal(t.title,"Notte di neon");assert.equal(t.state,"waiting");
 assert.equal((await call({id,part:0,data:"CCCC"})).status,404,"a whole track does not change");
 assert.deepEqual((await call({id,remove:true})).tracks,[]);
 for(const bad of [{title:"",seconds:75,parts:1},{title:"x",seconds:5,parts:1},{title:"x",seconds:75,parts:99},{title:"x",seconds:75,parts:1,bpm:"9'"}])assert.equal((await call(bad)).status,400);
});
test("at most five wait, and an upload cut short is forgotten after an hour",async()=>{
 const {call,offer}=desk();
 for(let i=0;i<MOST_WAITING-1;i++)await offer("t"+i);
 await call({title:"a metà",seconds:75,parts:2});
 assert.equal((await call({title:"x",seconds:75,parts:1})).status,409);
 assert.equal((await call({title:"x",seconds:75,parts:1},"v",now+3700000)).status,200);
});
test("the workshop takes the oldest track, and it is used only when the video is accepted",async()=>{
 const {env,call,offer}=desk(),db=env.DB,pass="a".repeat(64);
 await db.batch([...STUDIO_SCHEMA,...TRACK_SCHEMA].map(s=>db.prepare(s)));
 const first=await offer("prima"),second=await offer("seconda");
 await db.prepare("INSERT INTO studio_pass VALUES(?,?)").bind(createHash("sha256").update(pass).digest("hex"),now+3600000).run();
 const body=JSON.stringify({idea:{},copione:{battute:[]},tavole:{scene:[]},suono:{},montaggio:{},uscita:{}});
 for(const id of [1,2])await db.prepare("INSERT INTO studio_episodes(id,stage,title,body,created_at,updated_at) VALUES(?,'render','x',?,1,1)").bind(id,body).run();
 const run=async(x,at=now)=>(await runnerRequest({env,request:new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+pass},body:JSON.stringify(x)})},{now:at})).json();
 const {job}=await run({action:"job"});assert.equal(job.track.id,first);assert.equal(job.track.parts,2);
 assert.equal((await run({action:"track",episode:1,track:first,part:1})).data,"BBBB");
 const good={seconds:70,width:1080,height:1920,loudness:-14,peak:-1,black:0,silence:1,megabytes:20},state=async id=>(await call()).tracks.find(t=>t.id===id);
 await run({action:"result",episode:1,report:{...good,loudness:-30},track:first,track_played:true});assert.equal((await state(first)).state,"waiting","a refused video leaves it for the next try");
 await run({action:"result",episode:1,error:"rotto",track:first,track_played:true});assert.equal((await state(first)).state,"waiting");
 assert.equal((await run({action:"result",episode:1,report:good,track:first,track_played:true})).stage,"ready");
 assert.deepEqual([(await state(first)).state,(await state(first)).episode],["used",1]);
 assert.equal((await run({action:"track",episode:2,track:first,part:0})).error,"No track","its audio is gone");
 assert.equal((await run({action:"job"})).job,null,"QA alone must not release another episode");
 await db.prepare("INSERT INTO studio_releases(episode,version,bytes,state,updated_at) VALUES(1,'v',2000,'waiting',?)").bind(now).run();
 assert.equal((await run({action:"job"})).job.track.id,second);
 await run({action:"result",episode:2,report:good,track:second,track_played:false});assert.equal((await state(second)).state,"refused");
 await call({id:first,remove:true});assert.equal((await state(first)).state,"used","the record of a used track stays");
});
test("without the table or a track the workshop works as before",async()=>{
 const {env}=desk(),db=env.DB,pass="b".repeat(64);await db.batch(STUDIO_SCHEMA.map(s=>db.prepare(s)));
 await db.prepare("INSERT INTO studio_pass VALUES(?,?)").bind(createHash("sha256").update(pass).digest("hex"),now+3600000).run();
 const r=await runnerRequest({env,request:new Request("https://x/api/studio/runner",{method:"POST",headers:{Authorization:"Bearer "+pass},body:'{"action":"job"}'})},{now});assert.deepEqual(await r.json(),{job:null});
});
test("Ogg pages are chained and base64 joins across its blocks",()=>{
 const file=ogg(Array.from({length:120},(_,i)=>({data:new Uint8Array(200+i*4).fill(i),samples:960})),{total:114000}),v=new DataView(file.buffer);let o=0,n=0,last;
 while(o<file.length){assert.equal(String.fromCharCode(...file.subarray(o,o+4)),"OggS");assert.equal(v.getUint32(o+18,true),n++);last=[file[o+5],Number(v.getBigUint64(o+6,true))];const s=file[o+26];o+=27+s+file.subarray(o+27,o+27+s).reduce((a,b)=>a+b,0)}
 assert.equal(o,file.length);assert.deepEqual(last,[4,114312]);
 const b=Uint8Array.from({length:70001},(_,i)=>i*7);assert.equal(base64(b),Buffer.from(b).toString("base64"));
});

