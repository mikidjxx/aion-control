import test from "node:test";
import assert from "node:assert/strict";
import {rankSources} from "../src/learning.mjs";
test("reliable source ranks first",()=>assert.deepEqual(rankSources(["bad","good"],[{summary:JSON.stringify({sources:[{source:"bad",ok:false},{source:"good",ok:true}]})}]),["good","bad"]));
test("no history preserves available sources",()=>assert.deepEqual(rankSources(["a","b"],[]),["a","b"]));
test("a source that never answers is left out, one that answered once is not",async()=>{
 const {trainSourcePolicy}=await import("../src/continuous-learning.mjs");
 const now=Date.now(),run=(source,ok)=>({agent:"Crypto Work",started_at:new Date(now-60000).toISOString(),summary:JSON.stringify({sources:[{source,ok}]})});
 const dead=Array.from({length:5},()=>run("gdelt",false));
 for(let slot=0;slot<30;slot++)assert.ok(!trainSourcePolicy("Crypto Work",["githubissues"],dead,[],slot,now).selected.includes("gdelt"));
 assert.deepEqual(trainSourcePolicy("Crypto Work",["githubissues"],dead,[],0,now).silentSources,["gdelt"]);
 assert.deepEqual(trainSourcePolicy("Crypto Work",["githubissues"],[...dead,run("gdelt",true)],[],0,now).silentSources,[]);
 assert.deepEqual(trainSourcePolicy("Crypto Work",["githubissues"],dead.slice(1),[],0,now).silentSources,[]);
});
