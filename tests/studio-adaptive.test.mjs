import test from "node:test";
import assert from "node:assert/strict";
import {SHORT_PROFILE,shortScriptIssues,durationForProfile,chooseVideoRoute,randomShortSeed,adaptivePlan} from "../src/studio-adaptive.mjs";
import {ROLES} from "../src/studio-roles.mjs";
import {make,compactDirectionBrief} from "../src/studio.mjs";
import {finalCheck} from "../src/studio-runner.mjs";
const script={titolo:"The falling star",riassunto:"Un saltatore afferra la stella e salva il villaggio.",battute:[{chi:"",testo:"",azione:"Il cielo si apre sopra il villaggio",durata:3},{chi:"",testo:"",azione:"Il protagonista scatta verso la stella",durata:3},{chi:"",testo:"",azione:"Il protagonista salta oltre la voragine",durata:3},{chi:"",testo:"",azione:"Il protagonista afferra la stella cadente",durata:3},{chi:"",testo:"",azione:"La stella illumina tutto il villaggio",durata:3}]};
test("short profile validates real short timing without forcing dialogue or thirty scenes",()=>{
 assert.deepEqual(shortScriptIssues(script),[]);
 const input={formato_produzione:SHORT_PROFILE,idea:{ospite:{nome:"Pip"}},nomi:["Sky"]};
 const parsed=ROLES.sceneggiatore.parse(JSON.stringify(script),input);
 assert.equal(parsed.battute[0].durata,3);
 assert.deepEqual(ROLES.sceneggiatore.check(parsed,input),[]);
 assert.ok(shortScriptIssues({...script,battute:Array(30).fill(script.battute[0])}).length);
 const technical={seconds:18,width:1080,height:1920,loudness:-14,peak:-1,black:0,silence:0,megabytes:2};
 assert.deepEqual(finalCheck(technical,durationForProfile(SHORT_PROFILE)),[]);
 assert.ok(finalCheck(technical).length);
});
test("short script is one draft and independent review, rather than a three-act pipeline", async()=>{
 const calls=[],input={formato_produzione:SHORT_PROFILE,idea:{ospite:{nome:"Pip"}},nomi:["Sky"]};
 const d={room:()=>true,elapsed:()=>0,ask:async(role,prompt,data,parse)=>{calls.push({role,prompt,data});return {engine:role==="controllore"?"critic":"writer",value:role==="controllore"?{mark:9,defects:[]}:parse(JSON.stringify(script))}}};
 const r=await make(d,{},"sceneggiatore",input,{rounds:1});
 assert.equal(r.best.mark,9);assert.equal(calls.length,2);assert.ok(!calls[0].data.atto);assert.match(calls[0].prompt,/15–20/);
});
test("creative randomization is independent from route eligibility and reference constraints",()=>{
 assert.notEqual(randomShortSeed(()=>0),randomShortSeed(()=>.99));
 assert.equal(chooseVideoRoute({}),"awaiting_video_engine");
 assert.equal(chooseVideoRoute({direct:false,imageToVideo:true,workshop:true}),"image_to_video");
 assert.equal(chooseVideoRoute({direct:true,requiresReference:true,workshop:true}),"local_2_5d");
 assert.equal(adaptivePlan(SHORT_PROFILE).scenes[1],6);
});
test("combined direction validates all three outputs, never omitting metadata or editing",()=>{
 const brief=compactDirectionBrief(),input={copione:{battute:script.battute},scene:Array.from({length:5},()=>({}))},ok={suono:{musica:{atmosfera:"tesa",tempo:80},righe:Array.from({length:5},()=>({ritmo:1,pausa:.2,suono:"none"}))},montaggio:{scene:Array.from({length:5},()=>({movimento:"hold",effetto:"none",forza:.1}))},uscita:{titolo:"x",descrizione:"x",didascalia:"x",hashtag:[]}};
 assert.ok(brief.check(ok,input).length>=3);
 assert.throws(()=>brief.parse(JSON.stringify({suono:ok.suono}),input));
});
